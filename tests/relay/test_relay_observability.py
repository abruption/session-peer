"""Payload-free relay diagnostics; no credentials or external endpoints."""
import asyncio
import json
import os
import sys
import time
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

if sys.version_info < (3, 11) or os.name != 'posix':
    raise unittest.SkipTest('optional relay requires Unix Python 3.11+')
try:
    from websockets.datastructures import Headers
    import cryptography
except ImportError:
    raise unittest.SkipTest('optional relay dependencies not installed')
from session_peer_relay.auth import ControlAdmission, AdmissionDenied
from session_peer_relay.relay import Relay, correlation, observe


class Socket:
    def __init__(self, role, mode='normal'):
        self.lab_account = {'role': role, 'room': 'SECRET-ROOM', 'userId': 'SECRET-USER'}
        self.lab_expiry = time.monotonic()+30
        self.closed = asyncio.Event()
        self.close_codes = []
        self.mode = mode
        self.received = []
        self.request = SimpleNamespace(headers=Headers({
            'CF-Ray': 'a3f002df7a5c0b1f-NRT',
            'X-Session-Peer-Diagnostic': 'ea02e81c-d0f6-438b-a005-c8cb0226c939',
            'Cookie': 'SECRET-COOKIE', 'Authorization': 'SECRET-AUTH',
        }))

    async def send(self, data):
        if isinstance(data, bytes):
            if self.mode == 'slow':
                await asyncio.sleep(3)
            if self.mode == 'error':
                raise ConnectionResetError('SECRET-EXCEPTION')
            self.received.append(data)

    async def close(self, code=1000, reason=''):
        self.close_codes.append(code)
        self.closed.set()

    async def wait_closed(self):
        await self.closed.wait()

    async def frames(self):
        if self.lab_account['role'] == 'client':
            yield b'SECRET-PAYLOAD'
            if self.mode == 'normal':
                await asyncio.sleep(.03)
                return
        await self.closed.wait()

    def __aiter__(self):
        return self.frames()


class RelayObservability(unittest.IsolatedAsyncioTestCase):
    async def exercise(self, mode):
        relay = Relay([])
        client, receiver = Socket('client', mode), Socket('receiver', mode)
        with self.assertLogs('session_peer_relay.relay', level='WARNING') as logs:
            await asyncio.wait_for(asyncio.gather(relay.handler(client), relay.handler(receiver)), 5)
        raw = '\n'.join(logs.output)
        for sentinel in ['SECRET-ROOM', 'SECRET-USER', 'SECRET-COOKIE',
                         'SECRET-AUTH', 'SECRET-PAYLOAD', 'SECRET-EXCEPTION']:
            self.assertNotIn(sentinel, raw)
        events = [json.loads(record.getMessage().split(' ', 1)[1]) for record in logs.records]
        # An immediate forwarding error may close the opposite handler before
        # its attach notification. Preserve that scheduling behavior.
        self.assertEqual(sum(e['event'] == 'opened' for e in events), 2)
        self.assertEqual(sum(e['event'] == 'closed' for e in events), 2)
        self.assertIn(sum(e['event'] == 'attached' for e in events), (1, 2))
        self.assertEqual(len({e['pairId'] for e in events}), 1)
        self.assertEqual(len({e['connectionId'] for e in events}), 2)
        self.assertTrue(all(e['cfRay'] == 'a3f002df7a5c0b1f-NRT' for e in events))
        self.assertEqual(relay.waiting, {})
        self.assertEqual(relay.connections, set())
        return relay, receiver, next(e for e in events if e['event'] == 'closed' and e['role'] == 'client')

    async def test_successful_send_is_counted_without_claiming_ack(self):
        relay, receiver, event = await self.exercise('normal')
        self.assertEqual(len(receiver.received), 1)
        self.assertEqual(relay.forwarded_frames, 1)
        self.assertEqual(event['sendAttempts'], 1)
        self.assertEqual(event['sendCompletions'], 1)
        self.assertEqual(event['sendCompletedBytes'], len(b'SECRET-PAYLOAD'))
        self.assertNotIn('consumptionConfirmed', event)

    async def test_reset_is_classified_and_not_counted_as_forwarded(self):
        relay, receiver, event = await self.exercise('error')
        self.assertEqual(receiver.received, [])
        self.assertEqual((relay.forwarded_frames, relay.bytes), (0, 0))
        self.assertEqual(event['reason'], 'io_error')
        self.assertEqual(event['stage'], 'forward_send')
        self.assertEqual((event['receivedFrames'], event['sendAttempts'], event['sendCompletions']), (1, 1, 0))

    async def test_existing_two_second_timeout_is_unchanged(self):
        start = time.monotonic()
        relay, receiver, event = await self.exercise('slow')
        self.assertGreaterEqual(time.monotonic()-start, 2)
        self.assertLess(time.monotonic()-start, 3)
        self.assertEqual(event['reason'], 'forward_timeout')
        self.assertEqual(event['stage'], 'forward_send')
        self.assertEqual(relay.forwarded_frames, 0)

    async def test_cancellation_is_logged_and_propagated(self):
        relay = Relay([])
        ws = Socket('receiver')
        with self.assertLogs('session_peer_relay.relay', level='WARNING') as logs:
            task = asyncio.create_task(relay.handler(ws))
            await asyncio.sleep(.01)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
        last = json.loads(logs.records[-1].getMessage().split(' ', 1)[1])
        self.assertEqual(last['reason'], 'cancelled')
        self.assertTrue(ws.closed.is_set())

    async def test_authorization_error_keeps_fail_closed_policy(self):
        relay = Relay([], control=SimpleNamespace(active_status=lambda _: 'auth_state_io_error'))
        ws = Socket('receiver')
        with self.assertLogs('session_peer_relay.relay', level='WARNING') as logs:
            await asyncio.wait_for(relay.handler(ws), 2)
        last = json.loads(logs.records[-1].getMessage().split(' ', 1)[1])
        self.assertEqual(last['reason'], 'auth_state_io_error')
        self.assertIn(1008, ws.close_codes)

    def test_invalid_and_duplicate_headers_are_omitted(self):
        ws = Socket('client')
        ws.request.headers['CF-Ray'] = 'SECRET-DUPLICATE'
        ws.request.headers['X-Session-Peer-Diagnostic'] = 'SECRET-INVALID'
        self.assertEqual(correlation(ws), {})

    def test_logging_failure_cannot_break_forwarding(self):
        with patch('session_peer_relay.relay.logging.getLogger') as logger:
            logger.return_value.warning.side_effect = OSError('SECRET-LOG-ERROR')
            observe('closed', {}, time.monotonic())

    def test_authentication_failures_have_fixed_categories(self):
        control = ControlAdmission.__new__(ControlAdmission)
        for exc, expected in [(OSError('SECRET'), 'auth_state_io_error'),
                              (AdmissionDenied('SECRET'), 'auth_state_invalid'),
                              (RuntimeError('SECRET'), 'auth_check_error')]:
            control.state = Mock(side_effect=exc)
            self.assertEqual(control.active_status({}), expected)
            self.assertFalse(control.active({}))

    def test_valid_and_revoked_authorization_decisions_are_preserved(self):
        control = ControlAdmission.__new__(ControlAdmission)
        device = {'revoked': False, 'userId': 'owner', 'keyFingerprint': 'key', 'generation': 2}
        control.state = Mock(return_value={'devices': {'device': device, 'receiver': dict(device)}})
        account = {'devicePrincipal': 'device', 'receiverPrincipal': 'receiver',
                   'userId': 'owner', 'keyFingerprint': 'key', 'keyGeneration': 2}
        self.assertTrue(control.active(account))
        device['revoked'] = True
        self.assertEqual(control.active_status(account), 'authorization_inactive')
        self.assertFalse(control.active(account))

    def test_metrics_contract_is_unchanged(self):
        self.assertEqual(set(Relay([]).metrics()['counters']), {
            'handshakes', 'sessionsIssued', 'connectionsAccepted', 'rateRejected',
            'sessionCapacityRejected', 'connectionCapacityRejected',
            'unauthorizedRejected', 'byteBudgetClosed', 'forwardedFrames', 'forwardedBytes',
        })
