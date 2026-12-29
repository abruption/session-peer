"""Identity lifecycle tests against real TLS and a deterministic native socket."""
import asyncio
import json
import sqlite3
import subprocess
import sys
import unittest
import uuid
from unittest import mock

from tests.relay import test_native_relay as native_tests
from session_peer_relay.app import exchange, open_channel, request
from session_peer_relay.identity import fingerprint
from session_peer_relay.rotation import local_prepare, remote_commit, remote_prepare, rotate
from session_peer_relay.store import Store, Rejected


class Lifecycle(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = native_tests.NativeRelay.asyncSetUp
    asyncTearDown = native_tests.NativeRelay.asyncTearDown
    call = native_tests.NativeRelay.call

    async def test_rotated_first_pair_fails_closed_until_invitation_direction_is_reversed(self):
        from session_peer_relay.app import Receiver, pair
        self.assertTrue((await rotate(self.client, str(uuid.uuid4()), 'direct', None))['ok'])
        extra = Store(self.root/'new-peer')
        receivers, listeners = [], []
        try:
            for store in (extra, self.client):
                receiver = Receiver(store, self.policy)
                receivers.append(receiver)
                listeners.append(await receiver.listen('127.0.0.1', 0))
            routes = [{'direct': '127.0.0.1:'+str(listener.sockets[0].getsockname()[1])}
                      for listener in listeners]
            invite = extra.invite(routes[0])
            with self.assertRaisesRegex(Rejected, 'unproven_principal'):
                await pair(self.client, invite, 'direct')
            self.assertIsNone(extra.peer(self.client.device))
            self.assertIsNone(extra.db.execute('SELECT peer FROM invites WHERE id=?', (invite['id'],)).fetchone()[0])
            reverse = self.client.invite(routes[1])
            self.assertTrue((await pair(extra, reverse, 'direct'))['ok'])
            self.assertEqual(extra.peer(self.client.device)['status'], 'paired')
            self.assertEqual(extra.principal(self.client.key_id), self.client.device)
            self.assertEqual(self.client.peer(extra.device)['status'], 'paired')
            self.assertEqual(self.effects, [])
        finally:
            for listener in listeners:
                listener.close()
                await listener.wait_closed()
            for receiver in receivers:
                await receiver.close()
            extra.close()

    async def test_rotation_preserves_principal_and_receipt_across_restart(self):
        principal = self.client.device
        before_key = self.client.key_id
        ident = str(uuid.uuid4())
        body = {'target': 'review', 'message': 'one native effect'}
        first = await self.call('send', body, ident)
        self.assertTrue(first['ok'])
        operation = str(uuid.uuid4())
        result = await rotate(self.client, operation, 'direct', None)
        self.assertTrue(result['ok'], result)
        self.assertEqual(self.client.device, principal)
        self.assertNotEqual(self.client.key_id, before_key)
        duplicate = await self.call('send', body, ident, 'relay')
        self.assertTrue(duplicate['duplicate'], duplicate)
        self.assertEqual(len(self.effects), 1)
        self.client.close()
        self.client = Store(self.root/'client')
        self.assertEqual(self.client.device, principal)
        self.assertEqual(self.client.generation, 1)
        self.assertEqual((await rotate(self.client, operation, 'direct', None))['rotation'], 'active')
        self.assertTrue((await self.call('send', body, ident))['duplicate'])

    async def test_prepared_key_and_old_key_cannot_send_and_conflict_is_rejected(self):
        operation = str(uuid.uuid4())
        prepared = local_prepare(self.client, operation)
        result = await self.call('rotation.prepare', prepared['proposal'])
        self.assertEqual(result['rotation'], 'prepared')
        result = await self.call('send', {'target': 'review', 'message': 'blocked'})
        self.assertEqual(result['reason'], 'key_rotation_restricted')
        old_root = self.client.identity_root
        self.client.identity_root = self.client.root/prepared['directory']
        result = await self.call('send', {'target': 'review', 'message': 'blocked'})
        self.assertEqual(result['reason'], 'key_rotation_restricted')
        self.client.identity_root = old_root
        wrong = {**prepared['proposal'], 'generation': 88}
        with self.assertRaises(Rejected):
            remote_prepare(self.host, self.client.device, self.client.key_id, wrong)
        self.assertEqual(self.effects, [])

    async def test_lost_commit_response_resumes_with_same_keys_and_id(self):
        original = self.receiver.dispatch
        interrupted = False
        async def lose(peer, value):
            nonlocal interrupted
            result = await original(peer, value)
            if value.get('op') == 'rotation.commit' and not interrupted:
                interrupted = True
                # Simulate a lost response after durable commit, without retrying native work.
                return {'ok': False, 'status': 'unknown'}
            return result
        self.receiver.dispatch = lose
        operation = str(uuid.uuid4())
        first = await rotate(self.client, operation, 'direct', None)
        self.assertFalse(first['ok'], first)
        self.client.close()
        self.client = Store(self.root/'client')
        resumed = await rotate(self.client, operation, 'direct', None)
        self.assertTrue(resumed['ok'], resumed)
        self.assertEqual(self.client.generation, 1)
        self.assertEqual(self.host.db.execute('SELECT COUNT(*) FROM rotations').fetchone()[0], 1)

    async def test_revocation_survives_rotation_and_blocks_resume(self):
        operation = str(uuid.uuid4())
        await rotate(self.client, operation, 'direct', None)
        self.host.revoke(self.client.device)
        with self.assertRaises(Rejected):
            await self.call('list')

    async def revoke_cli(self, selector, expected_code=0):
        completed = await asyncio.to_thread(
            subprocess.run, [sys.executable, '-m', 'session_peer', 'device', 'revoke',
                             '--state', str(self.host.root), '--peer', selector],
            capture_output=True, text=True, timeout=15)
        self.assertEqual(completed.returncode, expected_code, completed.stderr)
        return json.loads(completed.stdout)

    async def test_revoke_current_key_closes_open_channel_and_reports_device_id(self):
        principal = self.client.device
        self.assertTrue((await rotate(self.client, str(uuid.uuid4()), 'direct', None))['ok'])
        key = self.client.key_id
        self.assertNotEqual(key, principal)
        channel = await open_channel(self.client, self.host.cert, self.invite['routes'], 'direct')
        try:
            await channel.send(request(self.client, self.host.device, 'probe'))
            self.assertTrue((await channel.recv())['ok'])
            result = await self.revoke_cli(key)
            self.assertTrue(result['ok'])
            self.assertEqual(result['revoked'], principal)
            self.assertEqual(self.host.peer(principal)['status'], 'revoked')
            keys = self.host.db.execute(
                'SELECT fingerprint,status FROM peer_keys WHERE principal=?', (principal,))
            self.assertEqual(dict(keys), {key: 'revoked', principal: 'revoked'})
            self.assertEqual(await asyncio.wait_for(channel.raw.recv(), 5), b'')
            for selector in (key, principal):
                result = await self.revoke_cli(selector)
                self.assertTrue(result['ok'])
                self.assertEqual(result['revoked'], principal)
        finally:
            await channel.close()
        with self.assertRaises(Rejected):
            await self.call('list')

    async def test_revoke_expired_retired_fingerprint(self):
        self.assertTrue((await rotate(self.client, str(uuid.uuid4()), 'direct', None))['ok'])
        previous = self.client.key_id
        self.assertTrue((await rotate(self.client, str(uuid.uuid4()), 'direct', None))['ok'])
        self.host.db.execute('UPDATE peer_keys SET expires=0 WHERE status="retired"')
        self.assertNotIn(previous, (self.client.device, self.client.key_id))
        self.assertEqual(self.host.revoke(previous), self.client.device)
        self.assertEqual(self.host.key_status(self.client.key_id), 'revoked')

    async def test_unknown_and_ambiguous_revocations_leave_pairing_intact(self):
        for value in ('not-a-device', 'b' * 64):
            result = await self.revoke_cli(value, 1)
            self.assertFalse(result['ok'])
            self.assertEqual(result['reason'], 'unknown_peer')
            self.assertNotIn('revoked', result)
        self.host.db.execute('UPDATE peer_keys SET principal=? WHERE fingerprint=?',
                             ('a' * 64, self.client.key_id))
        with self.assertRaisesRegex(Rejected, 'ambiguous_peer'):
            self.host.revoke(self.client.device)
        self.assertEqual((await self.revoke_cli(self.client.device, 1))['reason'], 'ambiguous_peer')
        self.assertEqual(self.host.peer(self.client.device)['status'], 'paired')
        self.assertEqual(self.host.key_status(self.client.key_id), 'active')

    async def test_revocation_rolls_back_both_updates_on_failure(self):
        self.host.db.execute("""CREATE TEMP TRIGGER interrupt_update BEFORE UPDATE ON peer_keys
                                BEGIN SELECT RAISE(ABORT, 'test failure'); END""")
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'test failure'):
            self.host.revoke(self.client.device)
        self.assertFalse(self.host.db.in_transaction)
        self.assertEqual(self.host.peer(self.client.device)['status'], 'paired')
        self.assertEqual(self.host.key_status(self.client.key_id), 'active')

    async def test_rotation_commit_rechecks_membership_under_write_lock(self):
        ident = str(uuid.uuid4())
        proposal = local_prepare(self.client, ident)['proposal']
        self.assertEqual((await self.call('rotation.prepare', proposal))['rotation'], 'prepared')
        pending = fingerprint(proposal['certificate'])
        with self.assertRaisesRegex(Rejected, 'unknown_peer'):
            self.host.revoke(pending)
        self.assertEqual(self.host.peer(self.client.device)['status'], 'paired')
        self.host.revoke(self.client.device)
        with self.assertRaisesRegex(Rejected, 'unpaired_device'):
            remote_commit(self.host, self.client.device, pending, ident)
        self.assertEqual(self.host.key_status(pending), 'revoked')

    async def test_revocation_does_not_end_the_callers_transaction(self):
        self.host.db.execute('BEGIN IMMEDIATE')
        try:
            with self.assertRaises(sqlite3.OperationalError):
                self.host.revoke(self.client.device)
            self.assertTrue(self.host.db.in_transaction)
            self.assertEqual(self.host.peer(self.client.device)['status'], 'paired')
            self.assertEqual(self.host.key_status(self.client.key_id), 'active')
        finally:
            self.host.db.execute('ROLLBACK')

    async def test_rotation_commit_rolls_back_if_key_activation_does_not_complete(self):
        ident = str(uuid.uuid4())
        proposal = local_prepare(self.client, ident)['proposal']
        self.assertEqual((await self.call('rotation.prepare', proposal))['rotation'], 'prepared')
        previous = self.client.key_id
        pending = fingerprint(proposal['certificate'])
        original_cert = self.host.peer(self.client.device)['certificate']
        self.host.db.execute("""CREATE TEMP TRIGGER test_activation_failure BEFORE UPDATE ON peer_keys
                                WHEN OLD.status = 'pending' AND NEW.status = 'active'
                                BEGIN SELECT RAISE(IGNORE); END""")
        try:
            with self.assertRaisesRegex(Rejected, 'rotation_generation_conflict'):
                remote_commit(self.host, self.client.device, pending, ident)
            self.assertFalse(self.host.db.in_transaction)
            self.assertEqual(self.host.key_status(previous), 'active')
            self.assertEqual(self.host.key_status(pending), 'pending')
            self.assertEqual(self.host.peer(self.client.device)['certificate'], original_cert)
            row = self.host.db.execute('SELECT status FROM rotations WHERE peer=? AND id=?',
                                       (self.client.device, ident)).fetchone()
            self.assertEqual(row[0], 'prepared')
        finally:
            self.host.db.execute('DROP TRIGGER test_activation_failure')

    async def test_exclusive_state_lock_refuses_active_clients(self):
        with self.assertRaisesRegex(Rejected, 'device_state_busy'):
            Store(self.client.root, exclusive=True)

    async def test_invalid_receiver_config_releases_lock_even_with_retained_traceback(self):
        from types import SimpleNamespace
        from session_peer_relay.cli import manage
        from session_peer_relay.identity import private_write
        policy = self.root/'invalid-policy.json'
        private_write(policy, 'invalid json')
        args = SimpleNamespace(action='serve', state=str(self.root/'failed-receiver'),
                               policy=str(policy), bind='127.0.0.1', port=0, relay=None)
        errors = []
        for _ in range(2):
            try:
                await manage('device', args)
            except Exception as error:
                errors.append(error)
        self.assertEqual(len(errors), 2)
        self.assertTrue(all(isinstance(e, json.JSONDecodeError) for e in errors))

    async def test_backup_restore_is_quarantined_and_keeps_receipts(self):
        from session_peer_relay.lifecycle import backup, restore, diagnostics
        from session_peer_relay.identity import private_write
        ident = str(uuid.uuid4())
        body = {'target': 'review', 'message': 'record before snapshot'}
        self.assertTrue((await self.call('send', body, ident))['ok'])
        policy = self.root/'policy.json'
        private_write(policy, json.dumps(self.policy))
        snapshot = self.root/'snapshot'
        backup(self.host, snapshot, policy)
        destination = self.root/'restored'
        result = restore(snapshot, destination)
        self.assertFalse(result['sendEnabled'])
        recovered = Store(destination)
        try:
            self.assertTrue(diagnostics(recovered)['recoveryRequired'])
            self.assertEqual(recovered.status(self.client.device, ident)['messageId'], ident)
            self.assertEqual(recovered.status(self.client.device, str(uuid.uuid4()))['status'], 'unknown')
            with self.assertRaisesRegex(Rejected, 'recovery_required'):
                recovered.begin(self.client.device, str(uuid.uuid4()), 'post snapshot ambiguity')
            self.assertEqual(len(self.effects), 1)
        finally:
            recovered.close()

    async def test_full_journal_keeps_duplicate_and_unknown_lookup(self):
        from session_peer_relay.lifecycle import diagnostics
        self.host.db.executemany('INSERT INTO requests VALUES(?,?,?,"pending",NULL)',
                                [(self.client.device, str(uuid.uuid4()), 'digest') for _ in range(10000)])
        result = diagnostics(self.host)
        self.assertEqual(result['journal']['level'], 'full')
        with self.assertRaisesRegex(Rejected, 'journal_full'):
            self.host.begin(self.client.device, str(uuid.uuid4()), 'new request')
        ident = self.host.db.execute('SELECT id FROM requests LIMIT 1').fetchone()[0]
        self.assertFalse(self.host.status(self.client.device, ident)['retryAllowed'])
        operation = str(uuid.uuid4())
        self.assertTrue((await rotate(self.client, operation, 'direct', None))['ok'])
        self.host.revoke(self.client.device)
        self.assertEqual(self.host.peer(self.client.device)['status'], 'revoked')

    async def test_interrupted_restore_never_publishes_usable_state(self):
        from session_peer_relay.lifecycle import backup, restore
        from session_peer_relay.identity import private_write
        policy = self.root/'restore-policy.json'
        private_write(policy, json.dumps(self.policy))
        snapshot, destination = self.root/'snapshot', self.root/'restored'
        backup(self.client, snapshot, policy)
        with mock.patch('session_peer_relay.lifecycle.sqlite3.connect', side_effect=RuntimeError('crash before quarantine')):
            with self.assertRaises(RuntimeError):
                restore(snapshot, destination)
        self.assertFalse(destination.exists())
        self.assertEqual(list(self.root.glob('.restore-*')), [])
        abandoned = self.root/'interrupted-staging'
        abandoned.mkdir(mode=0o700)
        private_write(abandoned/'restore-incomplete', 'incomplete')
        with self.assertRaisesRegex(Rejected, 'restore_incomplete'):
            Store(abandoned)

    async def test_restored_sender_blocks_effects_rotation_and_pairing(self):
        from session_peer_relay.lifecycle import backup, restore
        from session_peer_relay.identity import private_write
        from session_peer_relay.control import enroll
        policy = self.root/'restore-policy.json'
        private_write(policy, json.dumps(self.policy))
        ident = str(uuid.uuid4())
        self.assertTrue((await self.call('send', {'target': 'review', 'message': 'before snapshot'}, ident))['ok'])
        snapshot, destination = self.root/'snapshot', self.root/'restored'
        backup(self.client, snapshot, policy)
        restore(snapshot, destination)
        recovered = Store(destination)
        try:
            with self.assertRaisesRegex(Rejected, 'recovery_required'):
                await exchange(recovered, self.host.device, 'send', {'target': 'review', 'message': 'blocked'}, str(uuid.uuid4()), 'direct')
            with self.assertRaisesRegex(Rejected, 'recovery_required'):
                await rotate(recovered, str(uuid.uuid4()), 'direct', None)
            with self.assertRaisesRegex(Rejected, 'recovery_required'):
                recovered.invite({})
            with self.assertRaisesRegex(Rejected, 'recovery_required'):
                enroll(recovered, 'restored')
            status = await exchange(recovered, self.host.device, 'status', ident, route='direct')
            self.assertEqual(status['messageId'], ident)
            self.assertEqual(len(self.effects), 1)
            self.assertEqual(recovered.generation, 0)
        finally:
            recovered.close()

    async def test_retired_old_key_can_never_submit_again(self):
        original_root = self.client.identity_root
        ident = str(uuid.uuid4())
        self.assertTrue((await rotate(self.client, ident, 'direct', None))['ok'])
        self.client.identity_root = original_root
        result = await self.call('send', {'target': 'review', 'message': 'retired'})
        self.assertEqual(result['reason'], 'key_rotation_restricted')
        self.host.db.execute('UPDATE peer_keys SET expires=0 WHERE status="retired"')
        with self.assertRaises(Rejected):
            await self.call('list')
        self.assertEqual(self.effects, [])

    async def test_receiver_rotation_updates_pins_but_preserves_routes(self):
        from session_peer_relay.app import Receiver
        other = Receiver(self.client, {'targets': self.policy['targets'], 'peers': {
            self.host.device: {'capabilities': ['list', 'send'], 'targets': ['review']}}})
        listener = await other.listen('127.0.0.1', 0)
        try:
            self.host.db.execute('UPDATE peers SET routes=? WHERE id=?',
                (json.dumps({'direct': '127.0.0.1:'+str(listener.sockets[0].getsockname()[1])}), self.client.device))
            before = self.client.peer(self.host.device)
            result = await rotate(self.host, str(uuid.uuid4()), 'direct', None)
            self.assertTrue(result['ok'], result)
            after = self.client.peer(self.host.device)
            self.assertNotEqual(before['certificate'], after['certificate'])
            self.assertEqual(before['routes'], after['routes'])
            self.assertTrue((await self.call('list'))['ok'])
            # A newly paired device can consume a rotated receiver's invitation.
            from session_peer_relay.app import pair
            extra = Store(self.root/'extra')
            try:
                invite = self.host.invite(before['routes'])
                self.assertEqual(invite['v'], 2)
                self.assertTrue((await pair(extra, invite, 'direct'))['ok'])
            finally:
                extra.close()
        finally:
            listener.close(); await listener.wait_closed(); await other.close()
