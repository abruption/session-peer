"""Opt-in endpoint stage/error diagnostics, without payload or behavior changes."""
import asyncio
import json
import os
import struct
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

if sys.version_info < (3, 11) or os.name != 'posix':
    raise unittest.SkipTest('optional relay requires Unix Python 3.11+')
try:
    import websockets
    import cryptography
except ImportError:
    raise unittest.SkipTest('optional relay dependencies not installed')

from session_peer_relay import endpoint_observation as diag, wire
from session_peer_relay.app import Receiver


class EndpointObservation(unittest.IsolatedAsyncioTestCase):
    def test_explicit_opt_in_only(self):
        for value, expected in [('', False), ('true', False), ('1', True)]:
            with patch.dict(os.environ, {'SESSION_PEER_ENDPOINT_DIAGNOSTICS': value}):
                self.assertEqual(diag.enabled(), expected)

    def test_private_values_and_unknown_events_are_not_logged(self):
        observer = diag.Observation()
        observer.role = 'SECRET-ROLE'
        observer.ws = SimpleNamespace(response=SimpleNamespace(headers={'CF-Ray': 'SECRET-RAY'}))
        with self.assertLogs(diag.__name__, level='WARNING') as logs:
            observer.event('tls_failed', error='SECRET-EXCEPTION', byte_count=-1)
            observer.event('SECRET-PAYLOAD')
        self.assertEqual(len(logs.records), 1)
        self.assertNotIn('SECRET', logs.output[0])
        self.assertNotIn('error', json.loads(logs.records[0].getMessage().split(' ', 1)[1]))

    def test_log_failure_is_nonfatal_and_bounded(self):
        observer = diag.Observation()
        with patch.object(diag.logging, 'getLogger') as logger:
            logger.return_value.warning.side_effect = OSError('SECRET')
            for _ in range(600):
                observer.event('raw_receive', byte_count=2)
            self.assertEqual(logger.return_value.warning.call_count, 512)

    def test_darwin_tcp_abi_offsets(self):
        blob = bytearray(112)
        for offset, value in [(12, 123), (32, 456), (44, 78)]:
            struct.pack_into('=I', blob, offset, value)
        for offset, value in [(64, 1000), (72, 200), (88, 3000), (104, 4)]:
            struct.pack_into('=Q', blob, offset, value)
        sock = Mock()
        sock.getsockname.return_value = ('127.0.0.1', 12345)
        sock.getpeername.return_value = ('127.0.0.1', 443)
        sock.getsockopt.return_value = bytes(blob)
        ws = SimpleNamespace(transport=Mock())
        ws.transport.get_extra_info.return_value = sock
        with patch.object(diag.sys, 'platform', 'darwin'):
            value = diag.tcp_snapshot(ws)
        self.assertEqual((value['rtoMs'], value['sendBufferBytes'], value['rttMs']), (123, 456, 78))
        self.assertEqual((value['txBytes'], value['retransmitBytes'], value['rxBytes'], value['retransmitPackets']), (1000, 200, 3000, 4))

    async def test_tls_exception_is_preserved(self):
        channel = wire.Secure.__new__(wire.Secure)
        observer = diag.Observation()
        channel.raw = SimpleNamespace(observation=observer)
        exc = TimeoutError('SECRET')
        channel._handshake = AsyncMock(side_effect=exc)
        with self.assertLogs(diag.__name__, level='WARNING') as logs:
            with self.assertRaises(TimeoutError) as raised:
                await channel.handshake()
        self.assertIs(raised.exception, exc)
        self.assertNotIn('SECRET', '\n'.join(logs.output))
        rows = [json.loads(r.getMessage().split(' ', 1)[1]) for r in logs.records]
        self.assertEqual([r['event'] for r in rows], ['tls_start', 'tls_failed'])
        self.assertEqual(rows[-1]['error'], 'timeout')

    async def test_receiver_logs_suppressed_exception_category(self):
        observer = diag.Observation()
        raw = SimpleNamespace(observation=observer)
        # Receiver tracks transports in a set; use an identity-hashable wrapper.
        raw = Mock(observation=observer)
        receiver = Receiver.__new__(Receiver)
        receiver.connections = set()
        receiver.rejected = 0
        receiver.store = Mock()
        channel = Mock()
        channel.handshake = AsyncMock(side_effect=TimeoutError('SECRET'))
        channel.close = AsyncMock()
        with patch('session_peer_relay.app.context'), patch('session_peer_relay.app.Secure', return_value=channel):
            with self.assertLogs(diag.__name__, level='WARNING') as logs:
                await receiver.handle(raw)
        self.assertEqual(receiver.rejected, 1)
        channel.close.assert_awaited_once()
        self.assertFalse(receiver.connections)
        rows = [json.loads(r.getMessage().split(' ', 1)[1]) for r in logs.records]
        self.assertEqual(next(r for r in rows if r['event']=='receiver_failed')['error'], 'timeout')
        self.assertNotIn('SECRET', '\n'.join(logs.output))

    async def test_disabled_stream_has_no_diagnostic_header(self):
        ws = Mock()
        ws.recv = AsyncMock(return_value='{"relayAttached":true}')
        ws.close = AsyncMock()
        with patch.dict(os.environ, {'SESSION_PEER_ENDPOINT_DIAGNOSTICS': ''}), \
             patch.object(wire, 'admission', return_value='SECRET-COOKIE'), \
             patch.object(wire, 'PinnedConnect', new_callable=AsyncMock, return_value=ws) as connect:
            raw = await wire.relay_stream('wss://example.invalid/v1/connect', 'SECRET-CREDENTIAL')
            self.assertIsNone(raw.observation)
            self.assertEqual(connect.call_args.kwargs['additional_headers'], {'Cookie': 'SECRET-COOKIE'})
            await raw.close()

    async def test_enabled_loopback_probe_has_both_endpoint_stages(self):
        import test_relay_protocol as fixtures
        lab = fixtures.RelayLab()
        with patch.dict(os.environ, {'SESSION_PEER_ENDPOINT_DIAGNOSTICS': '1'}):
            with self.assertLogs(diag.__name__, level='WARNING') as logs:
                await lab.asyncSetUp()
                try:
                    await lab.pair('relay')
                    result = await fixtures.exchange(lab.client, lab.host.device, 'probe', route='relay', credential=lab.client_token)
                    self.assertTrue(result['ok'])
                finally:
                    await lab.asyncTearDown()
        rows = [json.loads(r.getMessage().split(' ', 1)[1]) for r in logs.records]
        events = {r['event'] for r in rows}
        self.assertTrue({'tls_ready', 'receiver_received', 'receiver_reply', 'readiness_ready'} <= events)
        if sys.platform == 'darwin':
            self.assertTrue(any(r.get('tcp', {}).get('available') is True for r in rows))
        for secret in (lab.host_token, lab.client_token, lab.invite['secret'], lab.client.device):
            self.assertNotIn(secret, '\n'.join(logs.output))
