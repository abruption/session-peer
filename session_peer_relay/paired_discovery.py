"""Explicit bounded discovery of existing paired state; never initializes Store.

SQLite may update WAL shared-memory locks. Preflight requires existing WAL
sidecars; a concurrent last SQLite owner closing can still cause SQLite itself
to recreate them during mode=ro open. No schema/data or identity writes occur.
"""
import asyncio
import concurrent.futures
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import threading
import time
import uuid

from cryptography import x509
from cryptography.hazmat.primitives import serialization

from .identity import private_path, private_read, fingerprint
from .store import Rejected

MAX_PEERS = 16
CONCURRENCY = 2
PEER_SECONDS = 10
TOTAL_SECONDS = 30
CLEANUP_SECONDS = 2
MAX_SESSIONS = 256
MAX_OUTPUT_BYTES = 256 * 1024
FINGERPRINT = re.compile(r'[a-f0-9]{64}')


def encoded(value):
    return json.dumps(value, ensure_ascii=True, separators=(',', ':')).encode('ascii')


class ExistingDiscoveryState:
    """Fail-closed existing-state facade, exposing only exchange's read methods."""
    def __init__(self, path):
        self.db = self.lock = None
        self.root = Path(os.path.abspath(os.path.expanduser(str(path))))
        try:
            for parent in (self.root, *self.root.parents):
                if parent.is_symlink():
                    raise Rejected('unsafe_device_state')
            private_path(self.root, True)
            if (self.root/'restore-incomplete').exists():
                raise Rejected('restore_incomplete')
            for name in ('identity.pem', 'identity.key', 'device.sqlite', 'state.lock'):
                private_path(self.root/name)
            self.lock = os.fdopen(os.open(self.root/'state.lock', os.O_RDONLY | os.O_NOFOLLOW), 'rb')
            fcntl.flock(self.lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
            # Require existing sidecars before opening a WAL snapshot. mode=ro
            # is not filesystem immutability: a concurrent last owner can close
            # and remove sidecars between this preflight and SQLite open.
            with (self.root/'device.sqlite').open('rb') as file:
                header = file.read(20)
            if len(header) != 20 or header[:16] != b'SQLite format 3\0':
                raise Rejected('unsupported_device_schema')
            for name in ('device.sqlite-wal', 'device.sqlite-shm'):
                target = self.root/name
                if header[18:20] == b'\x02\x02' or target.exists() or target.is_symlink():
                    try:
                        private_path(target)
                    except FileNotFoundError:
                        raise Rejected('wal_sidecars_missing') from None
            self.db = sqlite3.connect((self.root/'device.sqlite').as_uri()+'?mode=ro', uri=True,
                                      isolation_level=None, timeout=0)
            self.db.execute('PRAGMA query_only=ON')
            self.db.execute('BEGIN')
            required = {'metadata': {'key', 'value'}, 'peers': {'id', 'cert', 'status', 'expires', 'routes', 'capabilities'},
                        'peer_keys': {'fingerprint', 'principal', 'cert', 'generation', 'status', 'expires'},
                        'recovery_tombstones': {'principal'}, 'rotations': {'peer', 'status'}}
            for table, columns in required.items():
                if not columns.issubset({row[1] for row in self.db.execute('PRAGMA table_info('+table+')')}):
                    raise Rejected('unsupported_device_schema')
            metadata_rows = self.db.execute('SELECT key,value FROM metadata LIMIT 129').fetchall()
            if len(metadata_rows) > 128 or any(type(k) is not str or type(v) is not str or len(k)>128 or len(v)>65536 for k,v in metadata_rows):
                raise Rejected('unsupported_device_schema')
            meta = dict(metadata_rows)
            if len(meta) != len(metadata_rows):
                raise Rejected('unsupported_device_schema')
            if (self.db.execute('SELECT 1 FROM recovery_tombstones LIMIT 1').fetchone()
                    or 'recovery_required' in meta or ('recovery_origin' in meta and 'recovery_activation' not in meta)):
                raise Rejected('recovery_required')
            if 'local_rotation' in meta and json.loads(meta['local_rotation']).get('status') != 'active':
                raise Rejected('rotation_in_progress')
            self.device = meta.get('principal', '')
            if not FINGERPRINT.fullmatch(self.device):
                raise Rejected('invalid_device_identity')
            raw_generation = meta.get('generation', '')
            if not re.fullmatch(r'0|[1-9][0-9]{0,8}', raw_generation):
                raise Rejected('invalid_device_identity')
            self.generation = int(raw_generation)
            original_pem = private_read(self.root/'identity.pem')
            original_key = serialization.load_pem_private_key(private_read(self.root/'identity.key').encode(), None)
            original_cert = x509.load_pem_x509_certificate(original_pem.encode())
            if fingerprint(original_pem) != self.device or original_cert.public_key().public_numbers() != original_key.public_key().public_numbers():
                raise Rejected('invalid_device_identity')
            directory = meta.get('identity_directory')
            if directory is not None:
                if (not re.fullmatch(r'keys/[0-9a-f-]{36}', directory)
                        or str(uuid.UUID(directory[5:])) != directory[5:]):
                    raise Rejected('invalid_identity_directory')
                private_path(self.root/'keys', True)
                private_path(self.root/directory, True)
            self.identity_root = self.root/directory if directory else self.root
            self.cert = private_read(self.identity_root/'identity.pem')
            key = serialization.load_pem_private_key(private_read(self.identity_root/'identity.key').encode(), None)
            cert = x509.load_pem_x509_certificate(self.cert.encode())
            if cert.public_key().public_numbers() != key.public_key().public_numbers():
                raise Rejected('identity_key_mismatch')
            self.key_id = fingerprint(self.cert)
            if (self.generation == 0 and (directory is not None or self.key_id != self.device)) or (self.generation > 0 and directory is None):
                raise Rejected('invalid_device_identity')
            if self.generation > 0:
                saved = json.loads(meta.get('local_rotation', '{}'))
                proposal = saved.get('proposal', {})
                if (saved.get('directory') != directory or proposal.get('principal') != self.device
                        or proposal.get('generation') != self.generation or proposal.get('certificate') != self.cert
                        or proposal.get('id') != directory[5:]):
                    raise Rejected('invalid_device_identity')
            rows = self.db.execute('SELECT id,cert,status,expires,routes,capabilities FROM peers WHERE status="paired" ORDER BY id LIMIT ?', (MAX_PEERS+1,)).fetchall()
            self.omitted = max(0, len(rows)-MAX_PEERS)
            self.records = {}
            for ident, pem, status, expires, routes, capabilities in rows[:MAX_PEERS]:
                if not FINGERPRINT.fullmatch(ident):
                    raise Rejected('invalid_peer_identity')
                peer_key = fingerprint(pem)
                mapping = self.db.execute('SELECT principal,cert,generation,status FROM peer_keys WHERE fingerprint=?', (peer_key,)).fetchone()
                if not mapping or mapping[0] != ident or mapping[1] != pem or mapping[3] != 'active' or type(mapping[2]) is not int or mapping[2] < 0 or (mapping[2] == 0 and peer_key != ident):
                    raise Rejected('invalid_peer_identity')
                parsed_routes, parsed_caps = json.loads(routes), json.loads(capabilities)
                if type(parsed_routes) is not dict or not parsed_routes or set(parsed_routes)-{'direct', 'relay'} or any(type(v) is not str or len(v)>4096 for v in parsed_routes.values()):
                    raise Rejected('invalid_peer_routes')
                self.records[ident] = dict(certificate=pem, status=status, expires=expires, routes=parsed_routes, capabilities=parsed_caps)
        except BaseException:
            self.close()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def snapshot_token(self, ident):
        return hashlib.sha256(encoded([self.device, self.key_id, self.generation, self.records.get(ident)])).hexdigest()

    def peer(self, ident):
        return self.records.get(ident)

    def recovery_required(self):
        return False  # Prevalidated coherent snapshot, held under state lock.

    def close(self):
        if self.db is not None:
            self.db.close()
            self.db = None
        if self.lock is not None:
            self.lock.close()
            self.lock = None


def refused(device, status, route=None):
    return dict(device=device, status=status, complete=False, route=route, sessions=[], errors=[])


def normalize(device, result, agent=None):
    route = result.get('route') if result.get('route') in ('direct', 'relay') else None
    rows, errors = result.get('sessions', []), result.get('errors', [])
    if (type(rows) is not list or type(errors) is not list or type(result.get('ok')) is not bool
            or ((result.get('ok') or rows) and route is None)):
        return refused(device, 'invalid_response', route)
    if any(type(row) is not dict or type(row.get('target')) is not str
           or not re.fullmatch(r'[a-zA-Z0-9_-]{1,64}', row['target']) for row in rows):
        return refused(device, 'invalid_response', route)
    if agent:
        rows = [row for row in rows if row.get('agent') == agent]
    reason = result.get('reason')
    if len(rows) > MAX_SESSIONS or reason == 'response_capacity':
        status = 'truncated'
    elif result['ok'] and not errors:
        status = 'ok'
    elif rows:
        status = 'partial'
    elif reason in ('unsupported_operation', 'unsupported'):
        status = 'unsupported'
    elif reason == 'timeout':
        status = 'timeout'
    elif reason in ('peer_policy_denied', 'capability_denied', 'operation_denied',
                    'target_denied', 'key_rotation_restricted'):
        status = 'denied'
    else:
        status = 'unavailable'
    # Receiver strings remain untrusted; diagnostics are fixed classes only.
    return dict(device=device, route=route, status=status, complete=status == 'ok',
                sessions=rows[:MAX_SESSIONS],
                errors=[{'status': 'native_discovery_failed'}] if errors else [])


def worker():
    """Private fixed-operation entry point; no command/message interpreter."""
    try:
        raw = sys.stdin.buffer.read(16385)
        if len(raw)>16384:
            raise ValueError()
        config = json.loads(raw)
        if set(config) != {'state', 'device', 'route', 'admission', 'snapshot'} or not FINGERPRINT.fullmatch(config['device']) or config['route'] not in ('auto', 'direct', 'relay'):
            raise ValueError()
        from .app import exchange
        from .cli import credential
        state = ExistingDiscoveryState(config['state'])
        try:
            if state.snapshot_token(config['device']) != config['snapshot']:
                raise Rejected('state_changed')
            token = credential(config['admission'])
            result = asyncio.run(exchange(state, config['device'], 'list', route=config['route'], credential=token))
            output = encoded(result)
            if len(output)>128*1024:
                output = encoded({'ok': False, 'reason': 'response_capacity',
                                  'route': result.get('route') if result.get('route') in ('direct', 'relay') else None})
            sys.stdout.buffer.write(output)
        finally:
            state.close()
    except Rejected as exc:
        reason = str(exc) if str(exc) in ('peer_policy_denied', 'operation_denied', 'key_rotation_restricted', 'unpaired_device') else 'discovery_unavailable'
        sys.stdout.write(encoded({'ok': False, 'reason': reason}).decode('ascii'))
    except Exception:
        sys.stdout.write('{"ok":false,"reason":"discovery_unavailable"}')
    return 0


def discover(args):
    import session_peer as core
    state = None
    envelope = dict(schemaVersion=1, scope='paired', includesLocal=False, ok=False, complete=False, peers=[], omittedPeers=False)
    try:
        state = ExistingDiscoveryState(args.device_state)
        devices = list(state.records)
        envelope['omittedPeers'] = bool(state.omitted)
        started = time.monotonic()
        cutoff = started+TOTAL_SECONDS
        canceled = threading.Event()
        def query(device):
            if canceled.is_set() or time.monotonic() >= cutoff:
                return refused(device, 'timeout')
            config = dict(state=str(state.root), device=device, route=args.device_route, admission=args.relay_admission_file, snapshot=state.snapshot_token(device))
            deadline = min(cutoff, time.monotonic()+PEER_SECONDS)
            def clock():
                return deadline+.001 if canceled.is_set() else time.monotonic()
            proc = core.handoff_stream_child([sys.executable, '-m', 'session_peer_relay.paired_discovery', '_worker'],
                    encoded(config), deadline, deadline+CLEANUP_SECONDS, clock,
                    cwd=str(Path(__file__).resolve().parents[1]))
            if proc.reason or proc.returncode != 0 or proc.stdout_overflow or proc.cleanup_failed:
                return refused(device, 'timeout' if proc.reason in ('process_deadline', 'deadline_before_spawn') else 'unavailable')
            try:
                result = json.loads(proc.stdout)
                if type(result) is not dict:
                    raise ValueError()
                return normalize(device, result, args.agent)
            except (ValueError, TypeError, UnicodeError):
                return refused(device, 'invalid_response')
        with concurrent.futures.ThreadPoolExecutor(max_workers=CONCURRENCY) as pool:
            futures = {device: pool.submit(query, device) for device in devices}
            try:
                for device, future in futures.items():
                    try:
                        row = future.result()
                    except Exception:
                        row = refused(device, 'unavailable')
                    envelope['peers'].append(row)
            except KeyboardInterrupt:
                canceled.set()
                envelope['interrupted'] = True
                for device, future in futures.items():
                    if device not in {row['device'] for row in envelope['peers']}:
                        row = refused(device, 'interrupted')
                        if future.done() and not future.cancelled():
                            try:
                                row = future.result()
                            except (Exception, KeyboardInterrupt):
                                pass
                        envelope['peers'].append(row)
        # Reserve all summaries before adding sessions; capacity never erases
        # peers or makes incomplete discovery appear empty-successful.
        for peer in envelope['peers']:
            if len(encoded(envelope)) > MAX_OUTPUT_BYTES:
                peer['sessions'] = []
                peer['status'], peer['complete'] = 'truncated', False
        envelope['complete'] = not envelope['omittedPeers'] and all(row['complete'] for row in envelope['peers']) and not envelope.get('interrupted')
        envelope['ok'] = bool(envelope['complete'])
    except Rejected as exc:
        allowed = {'restore_incomplete', 'unsupported_device_schema', 'recovery_required', 'rotation_in_progress', 'invalid_device_identity', 'invalid_identity_directory', 'identity_key_mismatch', 'invalid_peer_identity', 'invalid_peer_routes', 'wal_sidecars_missing', 'unsafe_device_state'}
        envelope['reason'] = str(exc) if str(exc) in allowed else 'device_state_unavailable'
    except FileNotFoundError:
        envelope['reason'] = 'device_state_missing'
    except BlockingIOError:
        envelope['reason'] = 'device_state_busy'
    except (ValueError, PermissionError):
        envelope['reason'] = 'unsafe_or_invalid_device_state'
    except Exception:
        envelope['reason'] = 'device_state_unavailable'
    finally:
        if state is not None:
            state.close()
    return envelope


def invoke(args):
    import session_peer as core
    result = discover(args)
    human = 'Paired discovery: '+('complete' if result['complete'] else 'incomplete')
    if result.get('reason'):
        human += '\n'+result['reason']
    if result['omittedPeers']:
        human += '\nAdditional paired peers omitted (peer limit).'
    for peer in result['peers']:
        human += '\n'+peer['device']+' '+str(peer['route'] or '-')+' '+peer['status']
        for row in peer['sessions']:
            human += '\n  '+core.human_text(str(row.get('target', '')))+' '+core.human_text(str(row.get('agent', '')))+' '+core.human_text(str(row.get('id', row.get('sessionId', ''))))
    if args.json:
        print(encoded(result).decode('ascii'))
    else:
        print(human)
    return 130 if result.get('interrupted') else 0 if result['complete'] else 1


if __name__ == '__main__':
    sys.exit(worker() if sys.argv[1:] == ['_worker'] else 1)
