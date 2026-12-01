"""Explicit opt-in, bounded endpoint diagnostics; never inspect payload contents."""
import asyncio
import ipaddress
import json
import logging
import os
import re
import socket
import ssl
import struct
import sys
import time
import uuid


EVENTS = frozenset({'websocket_start', 'websocket_ready', 'websocket_failed',
    'attach_start', 'attach_ready', 'attach_failed', 'tls_start', 'tls_ready',
    'tls_failed', 'raw_receive', 'raw_send', 'raw_failed', 'tcp_sample',
    'receiver_start', 'receiver_read', 'receiver_received', 'receiver_dispatch',
    'receiver_reply', 'receiver_failed', 'receiver_closed', 'readiness_start',
    'readiness_ready', 'readiness_failed', 'closed'})
ERRORS = frozenset({'timeout', 'tls_error', 'connection_closed', 'io_error',
                    'end_of_stream', 'protocol_error', 'cancelled', 'other'})


def enabled():
    return os.environ.get('SESSION_PEER_ENDPOINT_DIAGNOSTICS') == '1'


def error_category(exc):
    if isinstance(exc, asyncio.CancelledError):
        return 'cancelled'
    if isinstance(exc, TimeoutError):
        return 'timeout'
    if isinstance(exc, ssl.SSLError):
        return 'tls_error'
    # Avoid exception text/repr and arbitrary class names.
    from websockets.exceptions import ConnectionClosed
    if isinstance(exc, ConnectionClosed):
        return 'connection_closed'
    if isinstance(exc, EOFError):
        return 'end_of_stream'
    if isinstance(exc, OSError):
        return 'io_error'
    if isinstance(exc, ValueError):
        return 'protocol_error'
    return 'other'


def tcp_snapshot(ws):
    """Darwin TCP_CONNECTION_INFO ABI, numeric metadata only; no packet capture."""
    transport = getattr(ws, 'transport', None)
    sock = transport.get_extra_info('socket') if transport else None
    if sock is None:
        return {'available': False}
    value = {'available': False}
    for name, method in (('local', 'getsockname'), ('remote', 'getpeername')):
        address = getattr(sock, method)()
        value[name] = {'ip': str(ipaddress.ip_address(address[0])), 'port': int(address[1])}
    if sys.platform == 'darwin':
        # Darwin public netinet/tcp.h: first 56 bytes then seven aligned uint64s.
        raw = sock.getsockopt(socket.IPPROTO_TCP, 0x106, 112)
        if len(raw) >= 112:
            value.update(available=True, abi='darwin_tcp_connection_info',
                         state=raw[0], rtoMs=struct.unpack_from('=I', raw, 12)[0],
                         sendBufferBytes=struct.unpack_from('=I', raw, 32)[0],
                         rttMs=struct.unpack_from('=I', raw, 44)[0],
                         txBytes=struct.unpack_from('=Q', raw, 64)[0],
                         retransmitBytes=struct.unpack_from('=Q', raw, 72)[0],
                         rxBytes=struct.unpack_from('=Q', raw, 88)[0],
                         retransmitPackets=struct.unpack_from('=Q', raw, 104)[0])
    return value


class Observation:
    def __init__(self):
        self.ident = str(uuid.uuid4())
        self.started = time.monotonic()
        self.ws = None
        self.role = 'unknown'
        self.count = 0
        self.sampler = None
        self.finished = False

    def event(self, event, *, error=None, byte_count=None, ok=None):
        # Logging, TCP metadata and validation failures cannot affect forwarding.
        try:
            if event not in EVENTS or self.count >= 512:
                return
            self.count += 1
            row = {'schemaVersion': 1, 'revision': 'endpoint-observe-v1',
                   'diagnosticId': self.ident, 'event': event,
                   'timeMs': int(time.time()*1000),
                   'elapsedMs': round((time.monotonic()-self.started)*1000, 3),
                   'role': self.role if self.role in ('client', 'receiver') else 'unknown'}
            if error in ERRORS:
                row['error'] = error
            if type(byte_count) is int and 0 <= byte_count <= 256*1024:
                row['bytes'] = byte_count
            if type(ok) is bool:
                row['ok'] = ok
            if self.ws is not None:
                try:
                    ray = self.ws.response.headers.get('CF-Ray', '')
                    if re.fullmatch(r'[a-fA-F0-9]{16}-[A-Z]{3}', ray):
                        row['cfRay'] = ray
                except Exception:
                    pass
                try:
                    row['tcp'] = tcp_snapshot(self.ws)
                except Exception:
                    row['tcp'] = {'available': False}
                for key in ('close_code',):
                    value = getattr(self.ws, key, None)
                    if type(value) is int:
                        row['closeCode'] = value
            logging.getLogger(__name__).warning('endpoint_observation %s', json.dumps(row, sort_keys=True))
        except Exception:
            pass

    def bind(self, ws):
        self.ws = ws
        async def sample():
            for _ in range(180):
                await asyncio.sleep(1)
                if self.finished:
                    return
                self.event('tcp_sample')
        self.sampler = asyncio.create_task(sample())

    def finish(self):
        if not self.finished:
            self.event('closed')
            self.finished = True
            if self.sampler:
                self.sampler.cancel()


def emit(raw, event, **fields):
    observation = getattr(raw, 'observation', None)
    if observation is not None:
        observation.event(event, **fields)
