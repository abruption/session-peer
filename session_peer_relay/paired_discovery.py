"""Opt-in listing of an existing inventory, with one bounded list worker per peer."""

import asyncio
import concurrent.futures
import contextlib
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import sys
import tempfile
import threading
import time
import uuid
from itertools import zip_longest

from cryptography import x509
from cryptography.hazmat.primitives import serialization

from .identity import private_path, private_read, fingerprint
from .store import Rejected
from .transport_errors import NoAuthenticatedRoute

MAX_SNAPSHOT_BYTES = 64 * 1024 * 1024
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


def _stamp(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def _source_files(directory_fd):
    files = {}
    for name in ('device.sqlite', 'device.sqlite-wal', 'device.sqlite-shm',
                 'device.sqlite-journal', 'restore-incomplete'):
        try:
            info = os.stat(name, dir_fd=directory_fd, follow_symlinks=False)
        except FileNotFoundError:
            if name == 'device.sqlite':
                raise
            continue
        if name == 'restore-incomplete':
            raise Rejected('restore_incomplete')
        if name == 'device.sqlite-journal':
            raise Rejected('device_state_busy')
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                or info.st_uid != os.getuid() or info.st_mode & 0o077):
            raise Rejected('unsafe_device_state')
        files[name] = _stamp(info)
    if sum(info[2] for info in files.values()) > MAX_SNAPSHOT_BYTES:
        raise Rejected('device_state_too_large')
    # A reader can change SHM bookkeeping without changing committed data.
    files.pop('device.sqlite-shm', None)
    return files


def _read_source(directory_fd, name, expected):
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory_fd)
    with os.fdopen(fd, 'rb') as source:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or _stamp(info) != expected:
            raise Rejected('device_state_busy')
        data = source.read(info.st_size + 1)
        if len(data) != info.st_size or _stamp(os.fstat(fd)) != expected:
            raise Rejected('device_state_busy')
        return data


def _copy_snapshot(root, directory):
    """Only called in a fresh child, never alongside a SQLite connection to the source.

    SQLite can recreate WAL sidecars on a read-only open. Read existing bytes
    twice, rejecting changes, and let SQLite recover the WAL on a private copy.
    The transient shared-memory index is rebuilt there, never copied.
    """
    directory_fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        files = _source_files(directory_fd)
        content = {name: _read_source(directory_fd, name, stamp) for name, stamp in files.items()}
        if _source_files(directory_fd) != files:
            raise Rejected('device_state_busy')
        for name, data in content.items():
            if _read_source(directory_fd, name, files[name]) != data:
                raise Rejected('device_state_busy')
        if (_source_files(directory_fd) != files
                or not os.path.samestat(os.fstat(directory_fd), root.lstat())):
            raise Rejected('device_state_busy')
    finally:
        os.close(directory_fd)
    database = content['device.sqlite']
    if not database.startswith(b'SQLite format 3\0') or len(database) < 100:
        raise Rejected('unsupported_device_schema')
    if content.get('device.sqlite-wal') and database[18:20] != b'\x02\x02':
        raise Rejected('device_state_busy')
    for name, data in content.items():
        fd = os.open(directory / name, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, 'wb') as target:
            target.write(data)
    return directory / 'device.sqlite'


class ExistingDiscoveryState:
    """Load a bounded existing snapshot without Store initialization or migration."""
    def __init__(self, path, scratch=None):
        self.lock = None
        selected = Path(path).expanduser().absolute()
        try:
            private_path(selected, True)
            self.root = selected.resolve(strict=True)
            if not os.path.samestat(selected.lstat(), self.root.lstat()):
                raise Rejected('unsafe_device_state')
            private_path(self.root, True)
            if os.path.lexists(self.root / 'restore-incomplete'):
                raise Rejected('restore_incomplete')
            for name in ('identity.pem', 'identity.key', 'state.lock'):
                private_path(self.root / name)
            lock_path = self.root / 'state.lock'
            fd = os.open(lock_path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            self.lock = os.fdopen(fd, 'rb')
            fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
            if not os.path.samestat(os.fstat(fd), lock_path.lstat()):
                raise Rejected('device_state_busy')
            if scratch is not None and Path(scratch).resolve().is_relative_to(self.root):
                raise Rejected('unsafe_device_state')
            # The parent also removes the outer scratch directory on timeout.
            with tempfile.TemporaryDirectory(dir=scratch, prefix='session-peer-snapshot-') as temp:
                copy = _copy_snapshot(self.root, Path(temp))
                with contextlib.closing(sqlite3.connect(copy.as_uri() + '?mode=ro', uri=True,
                                                      isolation_level=None, timeout=0)) as db:
                    db.execute('PRAGMA trusted_schema=OFF')
                    db.execute('PRAGMA query_only=ON')
                    db.execute('BEGIN')
                    self._load(db)
        except BaseException:
            self.close()
            raise

    def _load(self, db):
        required = {'metadata': {'key', 'value'}, 'peers': {'id', 'cert', 'status', 'expires', 'routes', 'capabilities'},
                    'peer_keys': {'fingerprint', 'principal', 'cert', 'generation', 'status', 'expires'},
                    'recovery_tombstones': {'principal'}, 'rotations': {'peer', 'status'}}
        for table, columns in required.items():
            if not columns.issubset({row[1] for row in db.execute('PRAGMA table_info('+table+')')}):
                raise Rejected('unsupported_device_schema')
        metadata_rows = db.execute('SELECT key,value FROM metadata LIMIT 129').fetchall()
        if len(metadata_rows) > 128 or any(
                not isinstance(key, str) or not isinstance(value, str)
                or len(key) > 128 or len(value) > 65536 for key, value in metadata_rows):
            raise Rejected('unsupported_device_schema')
        meta = dict(metadata_rows)
        if len(meta) != len(metadata_rows):
            raise Rejected('unsupported_device_schema')
        if (db.execute('SELECT 1 FROM recovery_tombstones LIMIT 1').fetchone()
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
        rows = db.execute('SELECT id,cert,status,expires,routes,capabilities FROM peers '
                          'WHERE status=? ORDER BY id LIMIT ?', ('paired', MAX_PEERS + 1)).fetchall()
        self.omitted = max(0, len(rows)-MAX_PEERS)
        self.records, self.failures = {}, {}
        for ident, pem, status, expires, routes, capabilities in rows[:MAX_PEERS]:
            if not FINGERPRINT.fullmatch(ident):
                raise Rejected('invalid_peer_identity')
            if db.execute("SELECT 1 FROM rotations WHERE peer=? AND status=? LIMIT 1",
                          (ident, 'prepared')).fetchone():
                self.failures[ident] = 'rotation_in_progress'
                continue
            try:
                self.records[ident] = self._peer_record(db, ident, pem, status, expires, routes, capabilities)
            except (ValueError, TypeError, AttributeError):
                self.failures[ident] = 'invalid_state'

    @staticmethod
    def _peer_record(db, ident, pem, status, expires, routes, capabilities):
        peer_key = fingerprint(pem)
        mapping = db.execute('SELECT principal,cert,generation,status FROM peer_keys '
                             'WHERE fingerprint=?', (peer_key,)).fetchone()
        if (not mapping or mapping[0] != ident or mapping[1] != pem or mapping[3] != 'active'
                or type(mapping[2]) is not int or mapping[2] < 0 or (mapping[2] == 0 and peer_key != ident)):
            raise Rejected('invalid_peer_identity')
        routes = json.loads(routes)
        if (not isinstance(routes, dict) or not routes or set(routes) - {'direct', 'relay'}
                or any(not isinstance(v, str) or not v or len(v) > 4096 for v in routes.values())):
            raise Rejected('invalid_peer_routes')
        return dict(certificate=pem, status=status, expires=expires, routes=routes,
                    capabilities=json.loads(capabilities))

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def snapshot_token(self, ident):
        return hashlib.sha256(encoded([self.device, self.key_id, self.generation, self.records.get(ident)])).hexdigest()

    def peer(self, ident):
        return self.records.get(ident)

    def recovery_required(self):
        return False  # Rejected during snapshot validation.

    def close(self):
        if self.lock is not None:
            self.lock.close()
            self.lock = None


def refused(device, status, route=None):
    return dict(device=device, status=status, complete=False, route=route, sessions=[], errors=[])


def normalize(device, result, agent=None):
    """Expose only target aliases and bounded session labels, never remote diagnostics."""
    import session_peer as core
    if not isinstance(result, dict) or type(result.get('ok')) is not bool:
        return refused(device, 'invalid_response')
    route = result.get('route')
    if route not in ('direct', 'relay'):
        route = None
    rows = result.get('sessions', None if result['ok'] else [])
    errors = result.get('errors', [])
    if (not isinstance(rows, list) or not isinstance(errors, list)
            or ((result['ok'] or rows) and route is None)):
        return refused(device, 'invalid_response', route)
    sessions = []
    for row in rows:
        if (not isinstance(row, dict) or not isinstance(row.get('target'), str)
                or not re.fullmatch(r'[a-zA-Z0-9_-]{1,64}', row['target'])):
            return refused(device, 'invalid_response', route)
        if row.get('agent') not in core.AGENTS.names():
            return refused(device, 'invalid_response', route)
        session = {'target': row['target']}
        for field in ('agent', 'id', 'name'):
            value = row.get(field)
            if value is not None:
                if not isinstance(value, str) or len(value) > 4096:
                    return refused(device, 'invalid_response', route)
                session[field] = value
        if type(row.get('pid')) is int:
            session['pid'] = row['pid']
        if (not agent or row['agent'] == agent) and len(sessions) <= MAX_SESSIONS:
            sessions.append(session)

    reason = result.get('reason')
    if len(sessions) > MAX_SESSIONS or reason == 'response_capacity':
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
    elif reason in ('device_state_busy', 'state_changed', 'rotation_in_progress'):
        status = reason
    elif reason in STATE_ERRORS:
        status = 'invalid_state'
    elif result.get('status') in ('refused', 'unknown'):
        status = result['status']
    else:
        status = 'unavailable'
    return dict(device=device, route=route, status=status, complete=status == 'ok',
                sessions=sessions[:MAX_SESSIONS], errors=[{'status': 'native_discovery_failed'}] if errors else [])


STATE_ERRORS = {'restore_incomplete', 'unsupported_device_schema', 'recovery_required',
                'rotation_in_progress', 'invalid_device_identity', 'invalid_identity_directory',
                'identity_key_mismatch', 'invalid_peer_identity', 'invalid_peer_routes',
                'device_state_busy', 'unsafe_device_state', 'device_state_too_large',
                'device_state_missing', 'unsafe_or_invalid_device_state', 'state_changed',
                'multiple_relay_destinations'}


def _inventory(state, admission):
    # A single static admission credential must never be fanned out to unrelated relays.
    if admission is not None:
        relays = {peer['routes'].get('relay') for peer in state.records.values()}
        if not admission or len(relays) != 1 or None in relays:
            raise Rejected('multiple_relay_destinations')
    devices = {ident: state.snapshot_token(ident) for ident in state.records}
    devices.update(state.failures)
    return {'ok': True, 'omitted': bool(state.omitted),
            'devices': dict(sorted(devices.items()))}


def _worker_result(config, inventory):
    from .app import exchange
    from .cli import credential

    fields = {'state', 'scratch', 'admission', 'deadline'}
    if not inventory:
        fields.update(('device', 'route', 'snapshot'))
    if (not isinstance(config, dict) or set(config) != fields or not config['state']
            or not isinstance(config['state'], str)):
        raise ValueError('invalid_request')
    scratch = Path(config['scratch'])
    private_path(scratch, True)
    if not inventory and (not FINGERPRINT.fullmatch(config['device'])
                          or not FINGERPRINT.fullmatch(config['snapshot'])
                          or config['route'] not in ('auto', 'direct', 'relay')):
        raise ValueError('invalid_request')
    with ExistingDiscoveryState(config['state'], scratch) as state:
        if inventory:
            return _inventory(state, config['admission'])
        device = config['device']
        if device not in state.records or state.snapshot_token(device) != config['snapshot']:
            raise Rejected('state_changed')
        token = credential(config['admission']) if config['admission'] else None
        remaining = min(PEER_SECONDS, config['deadline'] - time.monotonic())
        if remaining <= 0:
            return {'ok': False, 'reason': 'timeout'}
        call = exchange(state, device, 'list', route=config['route'], credential=token)
        return asyncio.run(asyncio.wait_for(call, timeout=remaining))


def worker(inventory=False):
    """Two fixed operations, local inventory and a single list-only request."""
    try:
        raw = sys.stdin.buffer.read(16385)
        if len(raw) > 16384:
            raise ValueError('invalid_request')
        # The wire frame is already bounded to 64 KiB. Even ASCII-escaped
        # JSON fits the supervised 1 MiB pipe, so filter before limiting rows.
        output = encoded(_worker_result(json.loads(raw), inventory))
    except TimeoutError:
        output = encoded({'ok': False, 'reason': 'timeout'})
    except NoAuthenticatedRoute as exc:
        reason = 'timeout' if any(item.get('reason') == 'timeout' for item in exc.route_failures) else 'unavailable'
        output = encoded({'ok': False, 'reason': reason})
    except Rejected as exc:
        reason = str(exc) if str(exc) in STATE_ERRORS else 'discovery_unavailable'
        output = encoded({'ok': False, 'reason': reason})
    except FileNotFoundError:
        output = encoded({'ok': False, 'reason': 'device_state_missing'})
    except BlockingIOError:
        output = encoded({'ok': False, 'reason': 'device_state_busy'})
    except (ValueError, PermissionError):
        output = encoded({'ok': False, 'reason': 'unsafe_or_invalid_device_state'})
    except Exception:
        output = encoded({'ok': False, 'reason': 'discovery_unavailable'})
    sys.stdout.write(output.decode('ascii'))
    return 0


def _run_child(config, deadline, clock, *, inventory=False):
    import session_peer as core
    # Raw file descriptors must not share a process with a live Store's POSIX
    # locks. The parent owns scratch cleanup even if the child is interrupted.
    mode = '_inventory' if inventory else '_worker'
    with tempfile.TemporaryDirectory(prefix='session-peer-list-', dir='/tmp') as scratch:
        proc = core.handoff_stream_child(
            [sys.executable, '-m', 'session_peer_relay.paired_discovery', mode],
            encoded({**config, 'scratch': scratch, 'deadline': deadline}),
            deadline, deadline + CLEANUP_SECONDS, clock,
            cwd=str(Path(__file__).resolve().parents[1]))
    if proc.interrupted:
        raise KeyboardInterrupt
    if proc.cleanup_failed:
        raise Rejected('child_cleanup_failed')
    if proc.reason in ('process_deadline', 'deadline_before_spawn'):
        return {'ok': False, 'reason': 'timeout'}
    if proc.reason or proc.stdout_overflow or proc.returncode != 0:
        return {'ok': False, 'reason': 'discovery_unavailable'}
    try:
        return json.loads(proc.stdout)
    except (ValueError, UnicodeError):
        return None


def _collect(devices, config, route, agent, cutoff, envelope):
    stopped = threading.Event()

    def query(device):
        if devices[device] in ('invalid_state', 'rotation_in_progress'):
            return refused(device, devices[device])
        now = time.monotonic()
        if stopped.is_set() or now >= cutoff:
            return refused(device, 'not_attempted')
        deadline = min(cutoff, now + PEER_SECONDS)
        canceled_at = None

        def clock():
            nonlocal canceled_at
            current = time.monotonic()
            if not stopped.is_set():
                return current
            if canceled_at is None:
                canceled_at = current
            return deadline + (current - canceled_at)

        request = dict(config, device=device, route=route, snapshot=devices[device])
        try:
            response = _run_child(request, deadline, clock)
        except Rejected:
            stopped.set()
            return refused(device, 'child_cleanup_failed')
        return normalize(device, response, agent)

    def collect_one(device, future):
        try:
            return future.result()
        except Exception:
            return refused(device, 'unavailable')

    with concurrent.futures.ThreadPoolExecutor(max_workers=CONCURRENCY) as pool:
        futures = {}
        try:
            for device in devices:
                futures[device] = pool.submit(query, device)
            for device, future in futures.items():
                envelope['peers'].append(collect_one(device, future))
        except KeyboardInterrupt:
            stopped.set()
            for future in futures.values():
                future.cancel()
            envelope['interrupted'] = True
            recorded = {row['device'] for row in envelope['peers']}
            for device in devices:
                if device in recorded:
                    continue
                future = futures.get(device)
                row = refused(device, 'interrupted')
                if future and future.done() and not future.cancelled():
                    with contextlib.suppress(KeyboardInterrupt):
                        row = collect_one(device, future)
                envelope['peers'].append(row)


def _limit_output(envelope):
    # Reserve all peer summaries before spending the remainder on session rows.
    sessions = [peer.pop('sessions') for peer in envelope['peers']]
    for peer in envelope['peers']:
        peer['sessions'] = []
    room = MAX_OUTPUT_BYTES - len(encoded(envelope)) - 32 * len(sessions) - 1
    for entries in zip_longest(*sessions):
        for peer, session in zip(envelope['peers'], entries):
            if session is None or peer.get('outputTruncated'):
                continue
            cost = len(encoded(session)) + 1
            if cost > room:
                if peer['status'] == 'ok':
                    peer['status'] = 'truncated'
                peer['outputTruncated'] = True
                peer['complete'] = False
                continue
            peer['sessions'].append(session)
            room -= cost


def discover(args):
    cutoff = time.monotonic() + TOTAL_SECONDS
    envelope = dict(schemaVersion=1, command='list', scope='paired', includesLocal=False, ok=False,
                    complete=False, peers=[], omittedPeers=False)
    try:
        if not args.device_state:
            raise Rejected('device_state_missing')
        state = str(Path(args.device_state).expanduser().absolute())
        admission = args.relay_admission_file
        if admission:
            admission = str(Path(admission).expanduser().absolute())
        config = dict(state=state, admission=admission)
        inventory = _run_child(config, min(cutoff, time.monotonic() + PEER_SECONDS),
                               time.monotonic, inventory=True)
        if not isinstance(inventory, dict) or inventory.get('ok') is not True:
            if not isinstance(inventory, dict):
                raise Rejected('device_state_unavailable')
            reason = inventory.get('reason')
            envelope['reason'] = reason if reason in STATE_ERRORS or reason == 'timeout' else 'device_state_unavailable'
            return envelope
        devices = inventory.get('devices')
        if (not isinstance(devices, dict) or len(devices) > MAX_PEERS
                or type(inventory.get('omitted')) is not bool
                or any(not FINGERPRINT.fullmatch(k) or
                       (v not in ('invalid_state', 'rotation_in_progress') and not FINGERPRINT.fullmatch(v))
                       for k, v in devices.items())):
            raise Rejected('device_state_unavailable')
        envelope['omittedPeers'] = inventory['omitted']
        _collect(devices, config, args.device_route, args.agent, cutoff, envelope)
        _limit_output(envelope)
        complete = (not envelope['omittedPeers'] and not envelope.get('interrupted')
                    and all(row['complete'] for row in envelope['peers']))
        envelope.update(complete=complete, ok=complete)
    except KeyboardInterrupt:
        envelope['interrupted'] = True
    except Rejected as exc:
        envelope['reason'] = str(exc) if str(exc) in STATE_ERRORS else 'device_state_unavailable'
    except Exception:
        envelope['reason'] = 'device_state_unavailable'
    return envelope


def invoke(args):
    result = discover(args)
    if args.json:
        print(encoded(result).decode('ascii'))
    else:
        print('Paired discovery: ' + ('complete' if result['complete'] else 'incomplete'))
        if result.get('reason'):
            print(result['reason'])
        if result['omittedPeers']:
            print('Additional paired peers omitted (peer limit).')
        for peer in result['peers']:
            print(peer['device'], peer['route'] or '-', peer['status'])
            for row in peer['sessions']:
                identifier = row.get('id', row.get('pid', ''))
                print(' ', row['target'], row['agent'], json.dumps(identifier, ensure_ascii=True))
    return 130 if result.get('interrupted') else 0 if result['complete'] else 1


if __name__ == '__main__':
    if sys.argv[1:] not in (['_inventory'], ['_worker']):
        sys.exit(1)
    sys.exit(worker(inventory=sys.argv[1] == '_inventory'))
