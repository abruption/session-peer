"""Opt-in paired inventory against private synthetic state and loopback TLS only."""
import asyncio
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
import uuid
from unittest import mock

if sys.version_info < (3, 11) or os.name != 'posix':
    raise unittest.SkipTest('paired discovery requires Unix Python 3.11+')
try:
    import cryptography
    import websockets
except ImportError:
    raise unittest.SkipTest('optional relay dependencies absent')

import session_peer as core
from session_peer_relay import paired_discovery as discovery
from session_peer_relay.app import Receiver
from session_peer_relay.identity import fingerprint, initialize, private_write
from session_peer_relay.rotation import local_prepare
from session_peer_relay.store import Store


TEMP_ROOT = Path(os.environ.get('SESSION_PEER_TEST_TMPDIR', tempfile.gettempdir()))


class SyntheticState:
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='codex-paired-test-', dir=TEMP_ROOT)
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.base.chmod(0o700)
        self.stores = []
        self.addCleanup(self.close_stores)

    def close_stores(self):
        for store in reversed(self.stores):
            store.close()

    def store(self, name):
        store = Store(self.base/name)
        self.stores.append(store)
        self.private_sidecars(store)
        return store

    def private_sidecars(self, store):
        for path in store.root.iterdir():
            if path.is_file():
                path.chmod(0o600)

    def peer(self, store, other, status='paired', ident=None, route=None):
        generation = int(ident is not None)
        if ident is not None:
            # A principal has its own active certificate; never alias one key
            # to several principals merely to populate a larger snapshot.
            identity = self.base/('identity-'+str(uuid.uuid4()))
            initialize(identity)
            cert = (identity/'identity.pem').read_text()
            other = SimpleNamespace(device=ident, key_id=fingerprint(cert), cert=cert)
        ident = ident or other.device
        store.db.execute('INSERT OR REPLACE INTO peers VALUES(?,?,?,?,?,?)',
                         (ident, other.cert, status, time.time()+3600,
                          json.dumps(route or {'direct': '127.0.0.1:1'}), '["list"]'))
        store.db.execute('INSERT OR REPLACE INTO peer_keys VALUES(?,?,?,?,"active",0)',
                         (other.key_id, ident, other.cert, generation))
        self.private_sidecars(store)
        return ident

    def args(self, store=None, **extra):
        return SimpleNamespace(device_state=str(store.root if store else self.base/'absent'),
                               device_route='direct', relay_admission_file=None, agent=None,
                               json=True, **extra)

    def snapshot(self, root):
        if not root.exists():
            return None
        return {str(p.relative_to(root)): ('symlink', os.readlink(p)) if p.is_symlink()
                else ('directory', p.stat().st_mode & 0o777) if p.is_dir()
                else ('file', p.stat().st_mode & 0o777, p.read_bytes())
                for p in [root, *sorted(root.rglob('*'))]}

    def list_workers(self, side_effect):
        """Keep the real isolated inventory read, substituting only list workers."""
        primitive = core.handoff_stream_child
        def run(argv, *args, **kwargs):
            if argv[-1] == '_inventory':
                return primitive(argv, *args, **kwargs)
            return side_effect(argv, *args, **kwargs)
        return mock.patch.object(core, 'handoff_stream_child', side_effect=run)

    def process(self, payload=None, **overrides):
        fields = dict(stdout=json.dumps(payload if payload is not None else {'ok': True, 'sessions': [], 'route': 'direct'}).encode(),
                      stderr=b'', returncode=0, reason=None, spawned=True, interrupted=False,
                      stdout_overflow=False, stderr_overflow=False, cleanup_failed=False)
        fields.update(overrides)
        return core.HandoffProcessResult(**fields)


class ExistingStateTests(SyntheticState, unittest.TestCase):
    def test_missing_state_is_not_created_and_initializer_is_never_called(self):
        args = self.args()
        with mock.patch('session_peer_relay.store.Store', side_effect=AssertionError('initializer')), \
             mock.patch.object(discovery, '_collect') as child:
            result = discovery.discover(args)
        self.assertFalse(result['ok'])
        self.assertEqual(result['reason'], 'device_state_missing')
        self.assertFalse(Path(args.device_state).exists())
        child.assert_not_called()

    def test_partial_unsafe_and_symlink_state_stay_unchanged(self):
        partial = self.base/'partial'
        partial.mkdir(mode=0o700)
        private_write(partial/'identity.key', 'partial-fixture')
        unsafe = self.base/'unsafe'
        unsafe.mkdir(mode=0o755)
        link = self.base/'link'
        link.symlink_to(partial, target_is_directory=True)
        for root in (partial, unsafe, link):
            with self.subTest(root=root.name):
                before = self.snapshot(self.base)
                args = self.args(); args.device_state = str(root)
                with mock.patch.object(discovery, '_collect') as child:
                    result = discovery.discover(args)
                self.assertFalse(result['ok'])
                child.assert_not_called()
                self.assertEqual(before, self.snapshot(self.base))

    def test_idle_state_lists_without_recreating_wal_or_shm(self):
        client = self.store('closed')
        self.stores.remove(client)
        client.close()
        before = self.snapshot(client.root)
        self.assertNotIn('device.sqlite-wal', before)
        self.assertNotIn('device.sqlite-shm', before)
        result = discovery.discover(self.args(client))
        self.assertTrue(result['complete'], result)
        self.assertEqual(result['peers'], [])
        self.assertEqual(before, self.snapshot(client.root))

    def test_wal_read_observes_commits_and_leaves_the_writers_lock_held(self):
        client, host = self.store('client'), self.store('host')
        self.peer(client, host)
        client.db.execute('BEGIN IMMEDIATE')
        try:
            client.db.execute("UPDATE peers SET status='revoked'")
            snapshot = discovery._run_child({'state': str(client.root), 'admission': None},
                                            time.monotonic() + 5, time.monotonic, inventory=True)
            self.assertTrue(snapshot['ok'], snapshot)
            self.assertEqual(list(snapshot['devices']), [host.device])
            # The inventory reader must not drop process-owned SQLite locks.
            script = """import sqlite3, sys
db = sqlite3.connect(sys.argv[1], timeout=0)
try:
    db.execute('BEGIN IMMEDIATE')
except sqlite3.OperationalError as exc:
    if 'locked' not in str(exc):
        raise
else:
    raise AssertionError('lost write lock')
"""
            subprocess.run([sys.executable, '-c', script, str(client.root / 'device.sqlite')],
                           timeout=8, check=True)
        finally:
            client.db.rollback()

    def test_checkpoint_during_snapshot_is_refused_without_scratch_residue(self):
        client, host = self.store('client'), self.store('host')
        self.peer(client, host)
        scratch = self.base / 'scratch'
        scratch.mkdir(mode=0o700)
        reader = discovery._read_source
        def checkpoint(fd, name, expected):
            data = reader(fd, name, expected)
            if name == 'device.sqlite':
                client.db.execute('PRAGMA wal_checkpoint(TRUNCATE)')
            return data
        with mock.patch.object(discovery, '_read_source', side_effect=checkpoint), \
             self.assertRaisesRegex(discovery.Rejected, 'device_state_busy'):
            discovery.ExistingDiscoveryState(client.root, scratch)
        self.assertEqual(list(scratch.iterdir()), [])
        with discovery.ExistingDiscoveryState(client.root, scratch) as state:
            self.assertIn(host.device, state.records)
            self.assertEqual(list(scratch.iterdir()), [])

    def test_multiple_relay_destinations_reject_shared_admission_before_queries(self):
        client, host = self.store('client'), self.store('host')
        for i in (1, 2):
            self.peer(client, host, ident=f'{i:064x}', route={'relay': f'wss://site{i}.invalid/v1/connect'})
        args = self.args(client)
        args.device_route = 'relay'
        args.relay_admission_file = str(self.base / 'unused')
        with mock.patch.object(discovery, '_collect') as collect:
            result = discovery.discover(args)
        self.assertFalse(result['complete'])
        self.assertEqual(result['reason'], 'multiple_relay_destinations')
        collect.assert_not_called()

    def test_static_admission_requires_one_common_relay_for_all_selected_peers(self):
        state = SimpleNamespace(records={}, failures={}, omitted=False, snapshot_token=lambda device: 'a' * 64)
        direct = {'routes': {'direct': '127.0.0.1:1'}}
        relay = {'routes': {'relay': 'wss://relay.example.test/v1/connect'}}
        for records in ({}, {'one': direct}, {'one': relay, 'two': direct}):
            state.records = records
            with self.assertRaisesRegex(discovery.Rejected, 'multiple_relay_destinations'):
                discovery._inventory(state, 'fixture')
        state.records = {'one': relay, 'two': relay}
        self.assertEqual(len(discovery._inventory(state, 'fixture')['devices']), 2)

    def test_unusable_peer_does_not_discard_other_results(self):
        client, host = self.store('client'), self.store('host')
        healthy = self.peer(client, host)
        invalid = self.peer(client, self.store('invalid'))
        rotating = self.peer(client, self.store('rotating'))
        client.db.execute("UPDATE peers SET routes='{}' WHERE id=?", (invalid,))
        client.db.execute("INSERT INTO rotations(peer,id,status) VALUES(?,?,'prepared')",
                          (rotating, str(uuid.uuid4())))
        worker = mock.Mock(return_value=self.process())
        with self.list_workers(worker):
            result = discovery.discover(self.args(client))
        self.assertFalse(result['ok'])
        self.assertEqual({row['device']: row['status'] for row in result['peers']},
                         {healthy: 'ok', invalid: 'invalid_state', rotating: 'rotation_in_progress'})
        self.assertEqual(worker.call_count, 1)

    def test_inconsistent_snapshot_refuses_without_networking(self):
        client = self.store('changing')
        reader = discovery._read_source
        before = self.snapshot(client.root)
        def different_bytes(root, name, stamp):
            data = reader(root, name, stamp)
            if name == 'device.sqlite' and different_bytes.seen:
                return data[:-1] + bytes([data[-1] ^ 1])
            if name == 'device.sqlite':
                different_bytes.seen = True
            return data
        different_bytes.seen = False
        with mock.patch.object(discovery, '_read_source', side_effect=different_bytes), \
             self.assertRaisesRegex(discovery.Rejected, 'device_state_busy'):
            discovery.ExistingDiscoveryState(client.root)
        self.assertEqual(before, self.snapshot(client.root))

    def test_sidecars_and_state_lock_require_private_regular_files(self):
        client = self.store('unsafe')
        for name in ('device.sqlite-wal', 'device.sqlite-shm', 'state.lock'):
            path = client.root / name
            with self.subTest(name=name):
                path.chmod(0o644)
                before = self.snapshot(client.root)
                with mock.patch.object(discovery, '_collect') as collect:
                    self.assertFalse(discovery.discover(self.args(client))['complete'])
                    collect.assert_not_called()
                self.assertEqual(before, self.snapshot(client.root))
                path.chmod(0o600)

    def test_committed_wal_snapshot_excludes_pending_revoked_and_does_not_write_data(self):
        client, host = self.store('client'), self.store('host')
        self.peer(client, host)
        pending, revoked = self.store('pending'), self.store('revoked')
        self.peer(client, pending, 'pending'); self.peer(client, revoked, 'revoked')
        before = self.snapshot(client.root)
        state = discovery.ExistingDiscoveryState(client.root)
        try:
            self.assertEqual(set(state.records), {host.device})
            self.assertEqual(state.device, client.device)
            self.assertFalse(hasattr(state, 'db'))
        finally:
            state.close()
        after = self.snapshot(client.root)
        self.assertEqual(before, after)

    def test_peer_snapshot_has_finite_bound_and_reports_omissions(self):
        client, host = self.store('client'), self.store('host')
        for index in range(discovery.MAX_PEERS+3):
            self.peer(client, host, ident=f'{index+1:064x}')
        state = discovery.ExistingDiscoveryState(client.root)
        try:
            self.assertEqual(len(state.records), 16)
            self.assertGreater(state.omitted, 0)
        finally:
            state.close()

    def test_last_store_close_between_preflight_and_open_never_recreates_sidecars(self):
        client = self.store('client')
        connect = discovery.sqlite3.connect
        observed = {}
        self.stores.remove(client)
        def close_before_open(*args, **kwargs):
            self.assertNotIn(str(client.root), str(args[0]))
            client.close()
            observed['before_open'] = {p.name for p in client.root.iterdir()}
            result = connect(*args, **kwargs)
            observed['after_open'] = {p.name for p in client.root.iterdir()}
            return result
        state = None
        try:
            with mock.patch.object(discovery.sqlite3, 'connect', side_effect=close_before_open):
                try:
                    state = discovery.ExistingDiscoveryState(client.root)
                except Exception:
                    observed['refused'] = True
                else:
                    observed['refused'] = False
            observed['after_reader'] = {p.name for p in client.root.iterdir()}
            self.assertFalse(observed['refused'])
            self.assertNotIn('device.sqlite-wal', observed['before_open'])
            self.assertNotIn('device.sqlite-shm', observed['before_open'])
            created = (observed.get('after_open', set()) | observed['after_reader'])-observed['before_open']
            self.assertFalse(created, {'createdSidecars': sorted(created), 'refused': observed['refused']})
        finally:
            if state is not None:
                state.close()

    def test_rotation_uses_current_identity_and_quarantine_refuses(self):
        client, host = self.store('client'), self.store('host')
        self.peer(client, host)
        saved = local_prepare(client, str(uuid.uuid4()))
        directory = saved['directory']
        saved['status'] = 'active'
        for key, value in [('identity_directory', directory), ('generation', '1'),
                           ('local_rotation', json.dumps(saved))]:
            client.db.execute('INSERT OR REPLACE INTO metadata VALUES(?,?)', (key, value))
        state = discovery.ExistingDiscoveryState(client.root)
        try:
            self.assertEqual(state.identity_root, client.root/directory)
            self.assertEqual(state.generation, 1)
            self.assertNotEqual(state.key_id, client.key_id)
        finally:
            state.close()
        for key, value in [('local_rotation', json.dumps({**saved, 'status': 'pending'})), ('recovery_required', '{}')]:
            client.db.execute('INSERT OR REPLACE INTO metadata VALUES(?,?)', (key, value))
            before = self.snapshot(client.root)
            with self.assertRaises(Exception):
                discovery.ExistingDiscoveryState(client.root)
            after = self.snapshot(client.root)
            for name in before:
                if name != 'device.sqlite-shm':
                    self.assertEqual(before[name], after[name], name)
            if key == 'local_rotation':
                client.db.execute('UPDATE metadata SET value=? WHERE key=?', (json.dumps(saved), key))
            else:
                client.db.execute('DELETE FROM metadata WHERE key=?', (key,))


class CollectionTests(SyntheticState, unittest.TestCase):
    def test_large_worker_response_is_filtered_before_the_output_budget(self):
        rows = [{'target': 'other', 'agent': 'codex', 'name': '😀' * 120}] * 105
        rows.append({'target': 'review', 'agent': 'claude', 'pid': 55})
        payload = {'ok': True, 'route': 'direct', 'sessions': rows}
        self.assertLess(len(json.dumps(payload, ensure_ascii=False).encode()), 64 * 1024)
        self.assertGreater(len(discovery.encoded(payload)), 128 * 1024)
        with mock.patch.object(discovery, '_worker_result', return_value=payload), \
             mock.patch.object(sys, 'stdin', SimpleNamespace(buffer=io.BytesIO(b'{}'))), \
             contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(discovery.worker(), 0)
        result = discovery.normalize('a' * 64, json.loads(output.getvalue()), 'claude')
        self.assertEqual(result['sessions'], [rows[-1]])
        self.assertTrue(result['complete'])

    def test_filter_precedes_session_limit_and_preserves_peer_status(self):
        codex = {'agent': 'codex', 'target': 'a'}
        claude = {'agent': 'claude', 'target': 'b'}
        for count in (0, 1, 256, 257):
            result = {'ok': True, 'route': 'direct', 'sessions': [codex] * 256 + [claude] * count}
            peer = discovery.normalize('a' * 64, result, 'claude')
            self.assertEqual(peer['complete'], count <= 256)
            self.assertEqual(peer['sessions'], [claude] * min(count, 256))
        for state in ('device_state_busy', 'state_changed'):
            peer = discovery.normalize('a' * 64, {'ok': False, 'reason': state})
            self.assertEqual(peer['status'], state)

    def test_cleanup_failure_stops_pending_workers(self):
        args = self.args()
        devices = {str(i): 'd' * 64 for i in range(4)}
        result = {'peers': []}
        with mock.patch.object(discovery, 'CONCURRENCY', 1), \
             mock.patch.object(core, 'handoff_stream_child', return_value=self.process(cleanup_failed=True)) as run:
            discovery._collect(devices, {'state': args.device_state}, 'direct', None,
                               time.monotonic() + 5, result)
        self.assertEqual(run.call_count, 1)
        self.assertEqual([p['status'] for p in result['peers']],
                         ['child_cleanup_failed', 'not_attempted', 'not_attempted', 'not_attempted'])

    def test_output_is_shared_across_peers(self):
        rows = [{'agent': 'claude', 'target': 'review', 'name': 'n' * 1100}] * 160
        envelope = {'peers': [discovery.normalize(str(i), {'ok': True, 'route': 'direct',
                                                            'sessions': rows}) for i in range(4)]}
        discovery._limit_output(envelope)
        self.assertTrue(all(peer['sessions'] and peer['outputTruncated'] for peer in envelope['peers']))
        self.assertLessEqual(len(discovery.encoded(envelope)) + 1, discovery.MAX_OUTPUT_BYTES)

    def test_text_output_quotes_multiline_identifiers_and_keeps_the_alias(self):
        peer = discovery.normalize('a' * 64, {'ok': True, 'route': 'direct', 'sessions': [
            {'agent': 'codex', 'id': 'line\nbreak\u202e', 'target': 'review', 'extra': 'not-for-display'}]})
        value = {'complete': True, 'peers': [peer], 'omittedPeers': False}
        with mock.patch.object(discovery, 'discover', return_value=value), \
             contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(discovery.invoke(SimpleNamespace(json=False)), 0)
        self.assertEqual(len(output.getvalue().splitlines()), 3)
        self.assertIn(r'review codex "line\nbreak\u202e"', output.getvalue())
        self.assertNotIn('not-for-display', output.getvalue())

    def test_unavailable_denied_and_truncation_are_independent(self):
        devices = [f'{i:064x}' for i in range(4)]
        payloads = [
            {'ok': False, 'reason': 'operation_denied'},
            {'ok': True, 'route': 'direct', 'sessions': [
                {'target': 'review', 'agent': 'claude', 'name': 'x' * 4000, 'untrusted': 'ignored'}] * 100},
            {'ok': False, 'reason': 'unsupported_operation'},
            {'ok': False, 'reason': 'unavailable'},
        ]
        envelope = {'peers': [discovery.normalize(device, payload)
                              for device, payload in zip(devices, payloads)]}
        discovery._limit_output(envelope)
        self.assertEqual([row['status'] for row in envelope['peers']],
                         ['denied', 'truncated', 'unsupported', 'unavailable'])
        self.assertLessEqual(len(discovery.encoded(envelope)), discovery.MAX_OUTPUT_BYTES)
        self.assertNotIn(b'untrusted', discovery.encoded(envelope))
        self.assertGreater(len(envelope['peers'][1]['sessions']), 0)

    def test_expired_total_budget_does_not_start_a_peer(self):
        result = {'peers': []}
        with mock.patch.object(discovery, '_run_child') as worker:
            discovery._collect({'d' * 64: 's'}, {}, 'direct', None, time.monotonic() - 1, result)
            worker.assert_not_called()
        self.assertEqual(result['peers'][0]['status'], 'not_attempted')
        self.assertFalse(result['peers'][0]['complete'])

    def test_mixed_results_remain_separate_with_fixed_operation_and_budgets(self):
        client, host = self.store('client'), self.store('host')
        devices = [self.peer(client, host, ident=f'{index+1:064x}') for index in range(5)]
        native = {'agent': 'codex', 'id': 'same-native-id', 'target': 'review'}
        outcomes = {devices[0]: self.process({'ok': True, 'sessions': [native], 'route': 'direct'}),
                    devices[1]: self.process({'ok': True, 'sessions': [native], 'route': 'relay'}),
                    devices[2]: self.process({'ok': False, 'reason': 'peer_policy_denied'}),
                    devices[3]: self.process(reason='process_deadline'),
                    devices[4]: self.process(stdout=b'{broken')}
        calls = []
        def child(argv, raw, cutoff, total, clock, **kwargs):
            config = json.loads(raw)
            calls.append(config)
            self.assertEqual(argv[1:], ['-m', 'session_peer_relay.paired_discovery', '_worker'])
            self.assertEqual(set(config), {'state', 'device', 'route', 'admission',
                                           'scratch', 'snapshot', 'deadline'})
            self.assertEqual(config['deadline'], cutoff)
            self.assertTrue(Path(config['scratch']).is_dir())
            self.assertRegex(config['snapshot'], r'^[a-f0-9]{64}$')
            self.assertLessEqual(cutoff-clock(), 10.1)
            self.assertAlmostEqual(total-cutoff, 2)
            return outcomes[config['device']]
        with self.list_workers(child), \
             mock.patch.object(core, 'collect_listing', side_effect=AssertionError('local discovery')):
            result = discovery.discover(self.args(client))
        self.assertEqual(result['schemaVersion'], 1)
        self.assertEqual(result['scope'], 'paired')
        self.assertFalse(result['includesLocal'])
        self.assertFalse(result['complete']); self.assertFalse(result['ok'])
        self.assertEqual([p['status'] for p in result['peers']], ['ok', 'ok', 'denied', 'timeout', 'invalid_response'])
        self.assertEqual([p['device'] for p in result['peers']], devices)
        self.assertEqual(result['peers'][0]['sessions'], result['peers'][1]['sessions'])
        self.assertEqual(len(calls), 5)

    def test_session_output_and_peer_limits_are_explicit_and_finite(self):
        self.assertEqual((discovery.MAX_PEERS, discovery.CONCURRENCY, discovery.PEER_SECONDS,
                          discovery.TOTAL_SECONDS, discovery.CLEANUP_SECONDS,
                          discovery.MAX_SESSIONS, discovery.MAX_OUTPUT_BYTES),
                         (16, 2, 10, 30, 2, 256, 256*1024))
        client, host = self.store('client'), self.store('host')
        for index in range(19):
            self.peer(client, host, ident=f'{index+1:064x}')
        rows = [{'target': 'review', 'agent': 'codex', 'id': str(i), 'name': 'x'*2048} for i in range(257)]
        child = mock.Mock(return_value=self.process({'ok': True, 'sessions': rows, 'route': 'direct'}))
        with self.list_workers(child):
            result = discovery.discover(self.args(client))
        self.assertEqual(child.call_count, 16)
        self.assertEqual(len(result['peers']), 16)
        self.assertTrue(result['omittedPeers'])
        self.assertFalse(result['complete'])
        self.assertLessEqual(len(discovery.encoded(result)), 256*1024)
        self.assertTrue(all(len(p['sessions']) <= 256 for p in result['peers']))
        self.assertTrue(all(p['status'] == 'truncated' for p in result['peers']))

    def test_concurrency_is_two_and_cancellation_stops_stalled_worker(self):
        client, host = self.store('client'), self.store('host')
        for index in range(4):
            self.peer(client, host, ident=f'{index+1:064x}')
        lock = threading.Lock(); admitted = threading.Event()
        active = maximum = 0
        def child(argv, raw, cutoff, total, clock, **kwargs):
            nonlocal active, maximum
            device = json.loads(raw)['device']
            with lock:
                active += 1; maximum = max(maximum, active)
                if active == 2:
                    admitted.set()
            try:
                self.assertTrue(admitted.wait(2))
                if device == f'{1:064x}':
                    raise KeyboardInterrupt()
                until = time.monotonic()+2
                while clock() < cutoff and time.monotonic() < until:
                    time.sleep(.005)
                self.assertGreaterEqual(clock(), cutoff, 'cancellation not delivered to admission worker')
                self.assertLess(clock(), total, 'cancellation consumed reserved cleanup budget')
                return self.process(reason='process_deadline')
            finally:
                with lock:
                    active -= 1
        started = time.monotonic()
        with self.list_workers(child):
            result = discovery.discover(self.args(client))
        self.assertLess(time.monotonic()-started, 2)
        self.assertEqual(maximum, 2)
        self.assertEqual(active, 0)
        self.assertTrue(result['interrupted'])
        self.assertFalse(result['complete'])
        self.assertEqual(len(result['peers']), 4)

    def test_invalid_rows_and_native_errors_cannot_be_success(self):
        for payload in ({'ok': True, 'sessions': {}}, {'ok': 1, 'sessions': []},
                        {'ok': True, 'route': 'direct'},
                        {'ok': True, 'sessions': [{'id': 'missing-alias'}]}):
            self.assertEqual(discovery.normalize('a'*64, payload)['status'], 'invalid_response')
        partial = discovery.normalize('a'*64, {'ok': False, 'sessions': [{'target': 'review', 'agent': 'codex'}], 'route': 'direct',
                                              'errors': [{'reason': 'secret-untrusted-error'}]})
        self.assertFalse(partial['complete'])
        self.assertEqual(partial['status'], 'partial')
        self.assertNotIn('secret-untrusted-error', json.dumps(partial))
        errors = discovery.normalize('a'*64, {'ok': True, 'sessions': [], 'errors': [{}], 'route': 'direct'})
        self.assertFalse(errors['complete'])
        self.assertEqual(discovery.normalize('a'*64, {'ok': True, 'sessions': []})['status'], 'invalid_response')

    def test_interrupt_preserves_success_already_completed_behind_first_future(self):
        client, host = self.store('client'), self.store('host')
        devices = [self.peer(client, host, ident=f'{index+1:064x}') for index in range(2)]
        completed = threading.Event()
        pool_type = discovery.concurrent.futures.ThreadPoolExecutor
        class ObservedPool(pool_type):
            def submit(self, fn, device):
                future = super().submit(fn, device)
                if device == devices[1]:
                    future.add_done_callback(lambda done: completed.set())
                return future
        def child(argv, raw, *args, **kwargs):
            if json.loads(raw)['device'] == devices[0]:
                self.assertTrue(completed.wait(2))
                raise KeyboardInterrupt()
            return self.process({'ok': True, 'sessions': [{'target': 'review', 'agent': 'codex'}], 'route': 'direct'})
        with self.list_workers(child), \
             mock.patch.object(discovery.concurrent.futures, 'ThreadPoolExecutor', ObservedPool):
            result = discovery.discover(self.args(client))
        self.assertTrue(result['interrupted'])
        self.assertEqual(result['peers'][0]['status'], 'interrupted')
        self.assertEqual(result['peers'][1]['status'], 'ok')
        self.assertEqual(result['peers'][1]['sessions'], [{'target': 'review', 'agent': 'codex'}])

    def test_worker_rejects_changed_snapshot_and_non_list_config_without_effect(self):
        client, host = self.store('client'), self.store('host')
        self.peer(client, host)
        state = discovery.ExistingDiscoveryState(client.root)
        try:
            token = state.snapshot_token(host.device)
        finally:
            state.close()
        config = dict(state=str(client.root), device=host.device, route='direct', admission=None,
                      deadline=time.monotonic() + discovery.PEER_SECONDS,
                      scratch=str(self.base), snapshot=token)
        client.db.execute('UPDATE peers SET routes=? WHERE id=?',
                          ('{"direct":"127.0.0.1:2"}', host.device))
        before = self.snapshot(client.root)
        for payload in (config, {**config, 'op': 'send', 'body': {'message': 'forbidden'}}):
            stdout = io.StringIO()
            with mock.patch.object(sys, 'stdin', SimpleNamespace(buffer=io.BytesIO(json.dumps(payload).encode()))), \
                 mock.patch.object(sys, 'stdout', stdout), \
                 mock.patch('session_peer_relay.app.exchange', new_callable=mock.AsyncMock) as exchange, \
                 mock.patch('session_peer_relay.cli.credential') as credential:
                self.assertEqual(discovery.worker(), 0)
            result = json.loads(stdout.getvalue())
            self.assertFalse(result['ok'])
            if 'op' not in payload:
                self.assertEqual(result['reason'], 'state_changed')
            exchange.assert_not_called()
            credential.assert_not_called()
        after = self.snapshot(client.root)
        self.assertEqual(set(before), set(after))
        for name in before:
            if name != 'device.sqlite-shm':
                self.assertEqual(before[name], after[name], name)


class CliTests(SyntheticState, unittest.TestCase):
    def test_explicit_relative_state_uses_callers_directory_and_outputs_json(self):
        client = self.store('closed')
        self.stores.remove(client)
        client.close()
        sender = self.base / 'sender'
        sender.mkdir()
        result = subprocess.run([sys.executable, core.__file__, 'list', '--paired',
                                 '--device-state', '../closed', '--json'], cwd=sender, timeout=15,
                                stdout=subprocess.PIPE, text=True)
        self.assertEqual(result.returncode, 0, result.stdout)
        envelope = json.loads(result.stdout)
        self.assertTrue(envelope['complete'])
        self.assertEqual(envelope['scope'], 'paired')
        self.assertFalse(envelope['includesLocal'])

    def test_missing_extra_returns_install_guidance_without_touching_state(self):
        path = self.base / 'absent'
        result = subprocess.run([sys.executable, '-S', core.__file__, 'list', '--paired',
                                 '--device-state', str(path), '--json'], cwd=self.base, timeout=10,
                                stdout=subprocess.PIPE, text=True)
        self.assertNotEqual(result.returncode, 0)
        payload = json.loads(result.stdout)
        self.assertEqual(payload['reason'], 'relay_dependencies_missing')
        self.assertIn('guidance', payload)
        self.assertFalse(path.exists())

    def test_abbreviation_cannot_opt_into_fanout(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            core.main(['list', '--pair', '--device-state', str(self.base)])

    def test_conflicts_and_implicit_state_refuse_before_any_state_or_discovery(self):
        tails = [[], ['--device-state', ''], ['--device-state', 'one', '--device-state', 'two']]
        for extra in (['--all'], ['--device', 'a'*64], ['--host', 'fixture'],
                      ['--preset', 'fixture'], ['--codex-home', 'fixture'],
                      ['--relay-login'], ['--with-target-generation'], ['--preset='], ['--codex-home='], ['--ssh-identity'],
                      ['--codex-source-limit=1'], ['--device-state=two'], ['--device-s=third'],
                      ['--relay-admission-file='], ['--device-route=direct', '--relay-admission-file=file']):
            tails.append(['--device-state', str(self.base/'absent'), *extra])
        for tail in tails:
            with self.subTest(tail=tail), \
                 mock.patch.object(discovery, 'discover', side_effect=AssertionError('state reached')) as discover, \
                 mock.patch.object(core, 'collect_listing', side_effect=AssertionError('local reached')) as local, \
                 mock.patch.object(core, 'optional_relay', side_effect=AssertionError('relay reached')) as relay, \
                 contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as raised:
                core.main(['list', '--paired', '--json', *tail])
            self.assertEqual(raised.exception.code, 2)
            for effect in (discover, local, relay):
                effect.assert_not_called()
        self.assertFalse((self.base/'absent').exists())

    def test_default_all_and_single_device_keep_existing_dispatch(self):
        payload = {'ok': True, 'sessions': [], 'discovery': {}}
        for tail in ([], ['--all']):
            args = core.build_parser().parse_args(['list', '--json', *tail])
            with mock.patch.object(discovery, 'invoke', side_effect=AssertionError('opt-in reached')), \
                 mock.patch.object(core, 'collect_listing', return_value=payload) as collect, \
                 mock.patch.object(core, 'emit'):
                self.assertEqual(core.cmd_list(args), 0)
            self.assertEqual(collect.call_args.args[0].all, bool(tail))
        args = core.build_parser().parse_args(['list', '--device', 'a'*64])
        relay = SimpleNamespace(invoke_core=mock.Mock(return_value=17))
        with mock.patch.object(discovery, 'invoke', side_effect=AssertionError('opt-in reached')), \
             mock.patch.object(core, 'optional_relay', return_value=relay):
            self.assertEqual(core.cmd_list(args), 17)
        relay.invoke_core.assert_called_once_with(args)


class LoopbackTests(SyntheticState, unittest.IsolatedAsyncioTestCase):
    def expire_after_admission(self, accepted, children):
        """Expire the worker budget only once the test server has observed the request."""
        primitive = core.handoff_stream_child
        def child(argv, source, cutoff, total, clock, **kwargs):
            expired_at = None
            def admission_clock():
                nonlocal expired_at
                if accepted.is_set():
                    if expired_at is None:
                        expired_at = time.monotonic()
                    return cutoff
                return clock()
            result = primitive(argv, source, cutoff, total, admission_clock, **kwargs)
            self.assertIsNotNone(expired_at)
            self.assertLess(time.monotonic() - expired_at, discovery.CLEANUP_SECONDS + 1)
            children.append(result)
            return result
        return self.list_workers(child)

    async def test_blocking_http_relay_admission_worker_is_terminated_and_reaped(self):
        client, host = self.store('client'), self.store('host')
        accepted = asyncio.Event()
        writers = []
        paths = []
        async def stall(reader, writer):
            writers.append(writer)
            line = await reader.readline()
            paths.append(line.decode('ascii').split()[1])
            await reader.readuntil(b'\r\n\r\n')
            accepted.set()
            await reader.read()
        server = await asyncio.start_server(stall, '127.0.0.1', 0)
        url = 'ws://127.0.0.1:'+str(server.sockets[0].getsockname()[1])+'/v1/connect'
        self.peer(client, host, route={'relay': url})
        token = self.base/'admission-token'
        private_write(token, 'synthetic_fixture_token_12345678901234567890')
        args = self.args(client)
        args.device_route = 'relay'
        args.relay_admission_file = str(token)
        children = []
        try:
            with self.expire_after_admission(accepted, children):
                result = await asyncio.wait_for(asyncio.to_thread(discovery.discover, args), 12)
            self.assertTrue(accepted.is_set(), 'worker never reached blocking HTTP admission')
            self.assertEqual(paths, ['/v1/session'])
            self.assertEqual(result['peers'][0]['status'], 'timeout')
            self.assertFalse(result['complete'])
            self.assertEqual(len(children), 1)
            self.assertTrue(children[0].spawned)
            self.assertEqual(children[0].reason, 'process_deadline')
            self.assertIsNotNone(children[0].returncode, 'worker admission executor was not reaped')
            self.assertFalse(children[0].cleanup_failed)
        finally:
            server.close()
            for writer in writers:
                writer.close()
                await writer.wait_closed()
            await server.wait_closed()

    async def test_stalled_direct_admission_worker_is_terminated_and_reaped(self):
        client, host = self.store('client'), self.store('host')
        accepted = asyncio.Event()
        writers = []
        async def stall(reader, writer):
            writers.append(writer)
            accepted.set()
            await reader.read()
        server = await asyncio.start_server(stall, '127.0.0.1', 0)
        self.peer(client, host, route={'direct': '127.0.0.1:'+str(server.sockets[0].getsockname()[1])})
        children = []
        try:
            with self.expire_after_admission(accepted, children):
                result = await asyncio.wait_for(asyncio.to_thread(discovery.discover, self.args(client)), 12)
            self.assertTrue(accepted.is_set(), 'fixture never admitted worker connection')
            self.assertFalse(result['complete'])
            self.assertEqual(result['peers'][0]['status'], 'timeout')
            self.assertEqual(len(children), 1)
            self.assertEqual(children[0].reason, 'process_deadline')
            self.assertTrue(children[0].spawned)
            self.assertIsNotNone(children[0].returncode, 'owned worker not reaped')
            self.assertFalse(children[0].cleanup_failed)
        finally:
            server.close()
            for writer in writers:
                writer.close()
                await writer.wait_closed()
            await server.wait_closed()

    async def test_real_fixed_list_worker_over_loopback_tls_without_native_effects(self):
        client, host = self.store('client'), self.store('host')
        self.peer(host, client)
        receiver = Receiver(host, {'targets': {'review': {'agent': 'claude', 'target': 'fixture'}},
                                   'peers': {client.device: {'capabilities': ['list'], 'targets': ['review']}}})
        operations = []
        async def native(target, op, *args, **kwargs):
            operations.append(op)
            self.assertEqual(op, 'list')
            return {'ok': True, 'sessions': [{'agent': 'codex', 'id': 'synthetic-id'}]}
        receiver.native.invoke = native
        server = await receiver.listen('127.0.0.1', 0)
        self.peer(client, host, route={'direct': '127.0.0.1:'+str(server.sockets[0].getsockname()[1])})
        before = host.db.execute('SELECT COUNT(*) FROM requests').fetchone()[0]
        before_client = self.snapshot(client.root)
        try:
            result = await asyncio.wait_for(asyncio.to_thread(discovery.discover, self.args(client)), 12)
            self.assertTrue(result['complete'], result)
            self.assertEqual(result['peers'][0]['sessions'][0]['target'], 'review')
            self.assertEqual(operations, ['list'])
            self.assertEqual(host.db.execute('SELECT COUNT(*) FROM requests').fetchone()[0], before)
            receiver.policy.peers[client.device]['capabilities'] = ['send']
            denied = await asyncio.wait_for(asyncio.to_thread(discovery.discover, self.args(client)), 12)
            self.assertFalse(denied['ok'])
            self.assertEqual(denied['peers'][0]['status'], 'denied')
            self.assertEqual(denied['peers'][0]['sessions'], [])
            self.assertEqual(operations, ['list'])
            self.assertEqual(before_client, self.snapshot(client.root))
        finally:
            server.close()
            await receiver.close()
            await server.wait_closed()
