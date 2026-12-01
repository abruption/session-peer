"""Opt-in paired inventory against private synthetic state and loopback TLS only."""
import asyncio
import contextlib
import io
import json
import os
from pathlib import Path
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
             mock.patch.object(core, 'handoff_stream_child') as child:
            result = discovery.discover(args)
        self.assertFalse(result['ok'])
        self.assertEqual(result['reason'], 'device_state_missing')
        self.assertFalse(Path(args.device_state).exists())
        child.assert_not_called()

    def test_partial_unsafe_symlink_and_missing_sidecar_are_unchanged(self):
        partial = self.base/'partial'
        partial.mkdir(mode=0o700)
        private_write(partial/'identity.key', 'partial-fixture')
        unsafe = self.base/'unsafe'
        unsafe.mkdir(mode=0o755)
        link = self.base/'link'
        link.symlink_to(partial, target_is_directory=True)
        closed = self.store('closed')
        self.stores.remove(closed)
        closed.close()  # SQLite removes WAL/SHM; read-only discovery must refuse.
        for root in (partial, unsafe, link, closed.root):
            with self.subTest(root=root.name):
                before = self.snapshot(self.base)
                args = self.args(); args.device_state = str(root)
                with mock.patch.object(core, 'handoff_stream_child') as child:
                    result = discovery.discover(args)
                self.assertFalse(result['ok'])
                child.assert_not_called()
                self.assertEqual(before, self.snapshot(self.base))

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
            with self.assertRaises(Exception):
                state.db.execute('DELETE FROM peers')
        finally:
            state.close()
        after = self.snapshot(client.root)
        # SQLite may touch lock bookkeeping in the already-existing SHM file.
        self.assertEqual(set(before), set(after))
        for name in before:
            if name != 'device.sqlite-shm':
                self.assertEqual(before[name], after[name], name)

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
            self.assertEqual(set(config), {'state', 'device', 'route', 'admission', 'snapshot'})
            self.assertRegex(config['snapshot'], r'^[a-f0-9]{64}$')
            self.assertLessEqual(cutoff-clock(), 10.1)
            self.assertAlmostEqual(total-cutoff, 2)
            return outcomes[config['device']]
        with mock.patch.object(core, 'handoff_stream_child', side_effect=child), \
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
        rows = [{'target': 'review', 'id': str(i), 'name': 'x'*2048} for i in range(257)]
        with mock.patch.object(core, 'handoff_stream_child', return_value=self.process({'ok': True, 'sessions': rows, 'route': 'direct'})) as child:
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
        with mock.patch.object(core, 'handoff_stream_child', side_effect=child):
            result = discovery.discover(self.args(client))
        self.assertLess(time.monotonic()-started, 2)
        self.assertEqual(maximum, 2)
        self.assertEqual(active, 0)
        self.assertTrue(result['interrupted'])
        self.assertFalse(result['complete'])
        self.assertEqual(len(result['peers']), 4)

    def test_invalid_rows_and_native_errors_cannot_be_success(self):
        for payload in ({'ok': True, 'sessions': {}}, {'ok': 1, 'sessions': []},
                        {'ok': True, 'sessions': [{'id': 'missing-alias'}]}):
            self.assertEqual(discovery.normalize('a'*64, payload)['status'], 'invalid_response')
        partial = discovery.normalize('a'*64, {'ok': False, 'sessions': [{'target': 'review'}], 'route': 'direct',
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
            return self.process({'ok': True, 'sessions': [{'target': 'review'}], 'route': 'direct'})
        with mock.patch.object(core, 'handoff_stream_child', side_effect=child), \
             mock.patch.object(discovery.concurrent.futures, 'ThreadPoolExecutor', ObservedPool):
            result = discovery.discover(self.args(client))
        self.assertTrue(result['interrupted'])
        self.assertEqual(result['peers'][0]['status'], 'interrupted')
        self.assertEqual(result['peers'][1]['status'], 'ok')
        self.assertEqual(result['peers'][1]['sessions'], [{'target': 'review'}])

    def test_worker_rejects_changed_snapshot_and_non_list_config_without_effect(self):
        client, host = self.store('client'), self.store('host')
        self.peer(client, host)
        state = discovery.ExistingDiscoveryState(client.root)
        try:
            token = state.snapshot_token(host.device)
        finally:
            state.close()
        config = dict(state=str(client.root), device=host.device, route='direct', admission=None, snapshot=token)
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
            self.assertFalse(json.loads(stdout.getvalue())['ok'])
            exchange.assert_not_called()
            credential.assert_not_called()
        after = self.snapshot(client.root)
        self.assertEqual(set(before), set(after))
        for name in before:
            if name != 'device.sqlite-shm':
                self.assertEqual(before[name], after[name], name)


class CliTests(SyntheticState, unittest.TestCase):
    def test_conflicts_and_implicit_state_refuse_before_any_state_or_discovery(self):
        tails = [[], ['--device-state', ''], ['--device-state', 'one', '--device-state', 'two']]
        for extra in (['--all'], ['--device', 'a'*64], ['--host', 'fixture'],
                      ['--preset', 'fixture'], ['--codex-home', 'fixture'],
                      ['--relay-login'], ['--with-target-generation'], ['--preset='], ['--codex-home=']):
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
        primitive = core.handoff_stream_child
        children = []
        def child(*child_args, **kwargs):
            result = primitive(*child_args, **kwargs)
            children.append(result)
            return result
        started = time.monotonic()
        try:
            with mock.patch.object(discovery, 'PEER_SECONDS', .25), \
                 mock.patch.object(core, 'handoff_stream_child', side_effect=child):
                result = await asyncio.wait_for(asyncio.to_thread(discovery.discover, args), 4)
            self.assertTrue(accepted.is_set(), 'worker never reached blocking HTTP admission')
            self.assertEqual(paths, ['/v1/session'])
            self.assertEqual(result['peers'][0]['status'], 'timeout')
            self.assertFalse(result['complete'])
            self.assertEqual(len(children), 1)
            self.assertTrue(children[0].spawned)
            self.assertEqual(children[0].reason, 'process_deadline')
            self.assertIsNotNone(children[0].returncode, 'worker admission executor was not reaped')
            self.assertFalse(children[0].cleanup_failed)
            self.assertLess(time.monotonic()-started, 3)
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
        primitive = core.handoff_stream_child
        children = []
        def child(*args, **kwargs):
            result = primitive(*args, **kwargs)
            children.append(result)
            return result
        started = time.monotonic()
        try:
            with mock.patch.object(discovery, 'PEER_SECONDS', .25), \
                 mock.patch.object(core, 'handoff_stream_child', side_effect=child):
                result = await asyncio.wait_for(asyncio.to_thread(discovery.discover, self.args(client)), 4)
            self.assertTrue(accepted.is_set(), 'fixture never admitted worker connection')
            self.assertFalse(result['complete'])
            self.assertEqual(result['peers'][0]['status'], 'timeout')
            self.assertEqual(len(children), 1)
            self.assertEqual(children[0].reason, 'process_deadline')
            self.assertTrue(children[0].spawned)
            self.assertIsNotNone(children[0].returncode, 'owned worker not reaped')
            self.assertFalse(children[0].cleanup_failed)
            self.assertLess(time.monotonic()-started, 3)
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
        try:
            result = await asyncio.wait_for(asyncio.to_thread(discovery.discover, self.args(client)), 12)
            self.assertTrue(result['complete'], result)
            self.assertEqual(result['peers'][0]['sessions'][0]['target'], 'review')
            self.assertEqual(operations, ['list'])
            self.assertEqual(host.db.execute('SELECT COUNT(*) FROM requests').fetchone()[0], before)
        finally:
            server.close()
            await receiver.close()
            await server.wait_closed()
