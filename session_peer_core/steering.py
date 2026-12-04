"""Explicit local steering through an operator-selected Codex App Server."""

import asyncio
import hashlib
import hmac
import struct


STEER_SERVER_VERSION = "0.174.0"
STEER_TIMEOUT = 12
STEER_TOKEN_LIFETIME_NS = 60_000_000_000
STEER_SOCKET_FRAME_LIMIT = 1024 * 1024


class SteerRefused(Exception):
    """Fixed diagnostic for a refusal before submission."""


def add_steer_parser(subparsers):
    steering = subparsers.add_parser("steer", help="opt in to steering an active local Codex turn")
    modes = steering.add_subparsers(dest="steer_mode", required=True)
    for mode in ("inspect", "submit"):
        sub = modes.add_parser(mode, help=f"{mode} against an existing App Server")
        endpoint = sub.add_mutually_exclusive_group(required=True)
        endpoint.add_argument("--app-server-socket", type=Path, help="private Unix socket (Linux and macOS)")
        endpoint.add_argument("--loopback-port", type=int, help="authenticated 127.0.0.1 WebSocket port (Windows)")
        sub.add_argument("--expected-codex-home", required=True, type=Path)
        sub.add_argument("--codex-bin", required=True, type=Path, help="trusted native server executable")
        sub.add_argument("--to", required=True, metavar="codex:UUID")
        sub.add_argument("--json", action="store_true", help="emit a structured steering result")
        sub.set_defaults(func=cmd_steer)
        if mode == "submit":
            sub.add_argument("--target-token", required=True)
            inputs = sub.add_mutually_exclusive_group(required=True)
            inputs.add_argument("--dry-run", action="store_true")
            inputs.add_argument("--stdin", action="store_true", help="read one UTF-8 message from stdin")
            inputs.add_argument("--message-file", type=Path, help="read one UTF-8 message from a regular file")


def local_steer_socket(path: Path) -> tuple[int, int]:
    if not path.is_absolute() or ".." in path.parts:
        raise SteerRefused("absolute_socket_required")
    uid = os.geteuid()
    for directory in reversed(path.parents):
        info = directory.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid not in (0, uid):
            raise SteerRefused("untrusted_socket_directory")
        # A root-owned sticky /tmp may contain a private directory owned by
        # the caller. The socket itself must never sit directly in /tmp.
        public_tmp = (directory in (Path("/tmp"), Path("/private/tmp"))
                      and directory != path.parent and info.st_uid == 0
                      and bool(info.st_mode & stat.S_ISVTX))
        if info.st_mode & 0o022 and not public_tmp:
            raise SteerRefused("untrusted_socket_directory")
        if directory == path.parent and (info.st_uid != uid or info.st_mode & 0o077):
            raise SteerRefused("private_socket_directory_required")
    info = path.lstat()
    if not stat.S_ISSOCK(info.st_mode) or info.st_uid != uid or info.st_mode & 0o077:
        raise SteerRefused("owned_private_socket_required")
    return info.st_dev, info.st_ino


def local_steer_peer(sock: socket.socket, binary: Path) -> tuple[str, int, str, int, int]:
    if sys.platform == "darwin":
        return darwin_steer_peer(sock, binary)
    size = struct.calcsize("iII")
    pid, uid, _ = struct.unpack("iII", sock.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, size))
    if pid <= 0 or uid != os.geteuid():
        raise SteerRefused("server_peer_unverified")
    if not binary.is_absolute():
        raise SteerRefused("absolute_codex_binary_required")
    process = Path("/proc") / str(pid)
    start = steer_process_start(process)
    actual = (process / "exe").stat()
    expected = binary.stat()
    if not stat.S_ISREG(expected.st_mode) or not os.path.samestat(actual, expected):
        raise SteerRefused("server_executable_mismatch")
    if steer_process_start(process) != start:
        raise SteerRefused("server_process_unverified")
    boot = Path("/proc/sys/kernel/random/boot_id").read_text(encoding="ascii").strip()
    return str(uuid.UUID(boot)), pid, start, actual.st_dev, actual.st_ino


def darwin_steer_peer(sock: socket.socket, binary: Path) -> tuple[int, str, int, int]:
    import ctypes

    pid = connected_inbox_pid(sock)
    if not pid or pid < 0 or agy_peer_uid(sock) != os.geteuid():
        raise SteerRefused("server_peer_unverified")
    start = _process_start_time(pid)
    proc_pidpath = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True).proc_pidpath
    proc_pidpath.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32]
    proc_pidpath.restype = ctypes.c_int
    image = ctypes.create_string_buffer(4096)
    if not start or proc_pidpath(pid, image, len(image)) <= 0:
        raise SteerRefused("server_process_unverified")
    actual = Path(os.fsdecode(image.value)).stat()
    expected = binary.stat()
    if not stat.S_ISREG(expected.st_mode) or not os.path.samestat(actual, expected):
        raise SteerRefused("server_executable_mismatch")
    if _process_start_time(pid) != start:
        raise SteerRefused("server_process_unverified")
    return pid, start, actual.st_dev, actual.st_ino


def windows_steer_path(path: Path) -> Path:
    """Require a plain, local path before Windows performs filesystem I/O."""
    import ctypes

    if (not path.is_absolute() or not re.fullmatch(r"[A-Za-z]:", path.drive)
            or ".." in path.parts):
        raise SteerRefused("windows_local_path_required")
    get_drive_type = ctypes.WinDLL("kernel32", use_last_error=True).GetDriveTypeW
    get_drive_type.argtypes = [ctypes.c_wchar_p]
    get_drive_type.restype = ctypes.c_uint
    if get_drive_type(path.anchor) not in (2, 3, 6):
        raise SteerRefused("windows_local_path_required")
    for node in (*reversed(path.parents), path):
        if getattr(node.lstat(), "st_file_attributes", 0) & 0x400:
            raise SteerRefused("windows_reparse_path_refused")
    return path


def windows_steer_peer(sock: socket.socket, binary: Path, deadline: float) -> tuple[int, str, int, int]:
    remote, local = sock.getpeername(), sock.getsockname()
    if remote[0] != "127.0.0.1" or local[0] != "127.0.0.1":
        raise SteerRefused("non_loopback_server")
    left = deadline - time.monotonic()
    if left <= 0:
        raise SteerRefused("steer_deadline")
    rows = _windows_process_inspect("steer-tcp-peer", json.dumps([remote[1], local[1]]), timeout=min(left, 3))
    if not rows or len(rows) != 1 or not isinstance(rows[0].get("image"), str):
        raise SteerRefused("server_peer_unverified")
    owner = rows[0]
    actual = windows_steer_path(Path(owner["image"])).stat()
    expected = windows_steer_path(binary).stat()
    if not stat.S_ISREG(expected.st_mode) or not os.path.samestat(actual, expected):
        raise SteerRefused("server_executable_mismatch")
    return owner["pid"], owner["startTime"], actual.st_dev, actual.st_ino


def steer_process_start(process: Path) -> str:
    with (process / "stat").open("r", encoding="utf-8", errors="replace") as status:
        fields = status.read(8192).rsplit(")", 1)[-1].split()
    if len(fields) < 20 or not fields[19].isdecimal():
        raise SteerRefused("server_process_unverified")
    return fields[19]


async def verify_steer_binary(binary: Path, peer: tuple) -> None:
    with binary.open("rb") as program, tempfile.TemporaryDirectory(prefix="codex-steer-version-") as profile:
        info = os.fstat(program.fileno())
        if (info.st_dev, info.st_ino) != peer[-2:]:
            raise SteerRefused("server_executable_mismatch")
        fd = program.fileno()
        executable = str(binary)
        options = {}
        if sys.platform == "linux":
            executable = f"/proc/self/fd/{fd}"
            options["pass_fds"] = (fd,)
        env = {"PATH": os.defpath, "HOME": profile, "CODEX_HOME": profile,
               "USERPROFILE": profile, "TEMP": profile, "TMP": profile, "TMPDIR": profile}
        if sys.platform == "win32" and os.environ.get("SystemRoot"):
            env["SystemRoot"] = os.environ["SystemRoot"]
        process = await asyncio.create_subprocess_exec(
            executable, "--version", cwd=profile, env=env, **options,
            stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )
        try:
            try:
                await process.stdout.readexactly(128)
            except asyncio.IncompleteReadError as output:
                if not os.path.samestat(info, binary.stat()):
                    raise SteerRefused("server_executable_mismatch")
                if (await process.wait() == 0
                        and output.partial.strip() == f"codex-cli {STEER_SERVER_VERSION}".encode("ascii")):
                    return
            raise SteerRefused("unsupported_server_version")
        finally:
            if process.returncode is None:
                try:
                    process.kill()
                except ProcessLookupError:
                    pass
                await asyncio.wait_for(process.wait(), 0.25)


def steer_token_clock() -> int:
    if hasattr(time, "CLOCK_BOOTTIME"):
        return time.clock_gettime_ns(time.CLOCK_BOOTTIME)
    if sys.platform == "win32":
        import ctypes
        clock = ctypes.WinDLL("kernel32").GetTickCount64
        clock.restype = ctypes.c_ulonglong
        return clock() * 1_000_000
    if sys.platform == "darwin" and hasattr(time, "CLOCK_MONOTONIC"):
        return time.clock_gettime_ns(time.CLOCK_MONOTONIC)
    return time.monotonic_ns()


def steer_token(identity: tuple, issued_at: int) -> str:
    material = json.dumps([issued_at, identity], ensure_ascii=True, separators=(",", ":")).encode("ascii")
    return f"{issued_at}.{hashlib.sha256(material).hexdigest()}"


def steer_token_issued_at(value: str) -> int:
    if not re.fullmatch(r"[0-9]{1,20}\.[0-9a-f]{64}", value):
        raise SteerRefused("invalid_target_token")
    issued_at = int(value.split(".", 1)[0])
    if not 0 <= steer_token_clock() - issued_at < STEER_TOKEN_LIFETIME_NS:
        raise SteerRefused("target_token_expired")
    return issued_at


def require_steer_token(value: str, identity: tuple) -> None:
    issued_at = steer_token_issued_at(value)
    if not hmac.compare_digest(value, steer_token(identity, issued_at)):
        raise SteerRefused("steer_target_changed")


class SteerRpc:
    def __init__(self, connection):
        self.connection = connection
        self.sequence = 0

    async def call(self, method: str, params: dict) -> dict:
        self.sequence += 1
        await self.connection.send(json.dumps({"id": self.sequence, "method": method, "params": params}))
        notifications = 0
        while True:
            frame = await self.connection.recv()
            if not isinstance(frame, str):
                raise SteerRefused("invalid_rpc_response")
            try:
                reply = json.loads(frame)
            except (ValueError, RecursionError):
                raise SteerRefused("invalid_rpc_response") from None
            if not isinstance(reply, dict):
                raise SteerRefused("invalid_rpc_response")
            if "id" not in reply:
                if not isinstance(reply.get("method"), str):
                    raise SteerRefused("invalid_rpc_response")
                notifications += 1
                if notifications > 256:
                    raise SteerRefused("notification_limit")
                continue
            if "method" in reply or type(reply["id"]) is not int or reply["id"] != self.sequence:
                raise SteerRefused("unexpected_rpc_interaction")
            if "error" in reply or not isinstance(reply.get("result"), dict):
                raise SteerRefused("rpc_not_confirmed")
            return reply["result"]


async def steer_inventory(rpc: SteerRpc, method: str, params: dict) -> list:
    query = dict(params, limit=100)
    seen = set()
    rows = []
    for _ in range(4):
        page = await rpc.call(method, query)
        data = page.get("data")
        if not isinstance(data, list) or len(data) > 100 or "nextCursor" not in page:
            raise SteerRefused("invalid_steer_inventory")
        rows.extend(data)
        cursor = page["nextCursor"]
        if cursor is None:
            return rows
        if not isinstance(cursor, str) or not cursor or len(cursor) > 512 or cursor in seen:
            raise SteerRefused("invalid_steer_inventory")
        seen.add(cursor)
        query["cursor"] = cursor
    raise SteerRefused("steer_inventory_limit")


async def inspect_steer_target(rpc: SteerRpc, home: Path, target: str) -> str:
    info = await rpc.call("initialize", {
        "clientInfo": {"name": "session_peer", "version": __version__},
        "capabilities": {"experimentalApi": True},
    })
    agent = info.get("userAgent")
    if not isinstance(agent, str) or not re.match(
            r"[^/\s]+/" + re.escape(STEER_SERVER_VERSION) + r"(?:\s|$)", agent):
        raise SteerRefused("unsupported_server_version")
    native_home = info.get("codexHome")
    if not isinstance(native_home, str) or not Path(native_home).is_absolute():
        raise SteerRefused("server_home_mismatch")
    if sys.platform == "win32" and native_home.startswith("\\\\?\\"):
        native_home = native_home[4:]
    native_path = Path(native_home)
    if sys.platform == "win32":
        native_path = windows_steer_path(native_path)
    if native_path.resolve(strict=True) != home.resolve(strict=True):
        raise SteerRefused("server_home_mismatch")
    await rpc.connection.send('{"method":"initialized"}')
    loaded = await steer_inventory(rpc, "thread/loaded/list", {})
    if loaded.count(target) != 1:
        raise SteerRefused("target_not_uniquely_loaded")
    thread = (await rpc.call("thread/read", {"threadId": target, "includeTurns": False})).get("thread")
    if (not isinstance(thread, dict) or thread.get("id") != target
            or thread.get("ephemeral") is not False or thread.get("canAcceptDirectInput") is not True):
        raise SteerRefused("direct_input_unverified")
    status = thread.get("status")
    if not isinstance(status, dict) or status.get("type") != "active" or status.get("activeFlags") != []:
        raise SteerRefused("unavailable_active_turn")
    page = await rpc.call("thread/turns/list", {
        "threadId": target, "limit": 2, "sortDirection": "desc", "itemsView": "notLoaded",
    })
    data = page.get("data")
    if (not isinstance(data, list) or not 1 <= len(data) <= 2
            or any(not isinstance(item, dict) or item.get("itemsView") != "notLoaded"
                   or item.get("items") != [] for item in data)
            or (len(data) == 2 and data[1].get("status") not in ("completed", "interrupted", "failed"))):
        raise SteerRefused("active_turn_unverified")
    turn = data[0]
    turn_id = turn.get("id")
    if (not isinstance(turn_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", turn_id)
            or turn.get("status") != "inProgress" or turn.get("itemsView") != "notLoaded"
            or turn.get("items") != []):
        raise SteerRefused("active_turn_unverified")
    features = await steer_inventory(rpc, "experimentalFeature/list", {"threadId": target})
    flags = [f.get("enabled") for f in features
             if isinstance(f, dict) and f.get("name") == "instant_interrupt"]
    if len(flags) != 1 or flags[0] is not True:
        raise SteerRefused("instant_interrupt_unverified")
    return turn_id



def steer_connector():
    from websockets.asyncio.client import connect

    class DirectSteerConnect(connect):
        def process_redirect(self, exc):
            return exc

    return DirectSteerConnect



def steer_file_message(path: Path) -> str:
    try:
        expected = path.lstat()
        if not stat.S_ISREG(expected.st_mode):
            raise SteerRefused("message_file_not_regular")
        with path.open("rb") as source:
            if not os.path.samestat(expected, os.fstat(source.fileno())):
                raise SteerRefused("message_file_changed")
            data = source.read(65537)
    except OSError:
        raise SteerRefused("message_file_unavailable") from None
    if len(data) > 65536:
        raise SteerRefused("message_file_too_large")
    try:
        return data.decode("utf-8")
    except UnicodeError:
        raise SteerRefused("message_file_invalid_utf8") from None


async def require_steer_authentication(port: int, binary: Path, connect, options, deadline: float) -> tuple:
    from websockets.exceptions import InvalidStatus

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.setblocking(False)
        await asyncio.get_running_loop().sock_connect(probe, ("127.0.0.1", port))
        owner = await asyncio.to_thread(windows_steer_peer, probe, binary, deadline)
        try:
            connection = await connect(f"ws://127.0.0.1:{port}/", sock=probe, **options)
        except InvalidStatus as error:
            if error.response.status_code != 401:
                raise SteerRefused("server_authentication_unverified") from None
            return owner
        try:
            await asyncio.wait_for(connection.close(), 0.25)
        except Exception:
            pass
        raise SteerRefused("server_authentication_required")


async def run_local_steer(args, target, text, deadline, effect, connect):
    windows = sys.platform == "win32"
    path = args.app_server_socket
    port = args.loopback_port
    endpoint = ("tcp", port) if windows else ("unix", str(path), *local_steer_socket(path))
    address = ("127.0.0.1", port) if windows else str(path)
    uri = f"ws://127.0.0.1:{port}/" if windows else "ws://localhost/"
    options = dict(proxy=None, ping_interval=None, compression=None, close_timeout=0.25,
                   open_timeout=5, max_size=STEER_SOCKET_FRAME_LIMIT)
    connection = None
    with socket.socket(socket.AF_INET if windows else socket.AF_UNIX, socket.SOCK_STREAM) as sock:
        sock.setblocking(False)

        async def owner():
            if windows:
                return await asyncio.to_thread(windows_steer_peer, sock, args.codex_bin, deadline)
            if local_steer_socket(path) != endpoint[2:]:
                raise SteerRefused("socket_replaced")
            return local_steer_peer(sock, args.codex_bin)

        async def exchange():
            nonlocal connection
            expected_peer = None
            headers = None
            if windows:
                token = os.environ.get("SESSION_PEER_STEER_TOKEN", "")
                if not re.fullmatch(r"[A-Za-z0-9_-]{32,128}", token):
                    raise SteerRefused("steering_token_required")
                expected_peer = await require_steer_authentication(port, args.codex_bin, connect, options, deadline)
                headers = {"Authorization": "Bearer " + token}
            await asyncio.get_running_loop().sock_connect(sock, address)
            peer = await owner()
            if expected_peer is not None and expected_peer != peer:
                raise SteerRefused("owner_replaced")
            await verify_steer_binary(args.codex_bin, peer)
            if await owner() != peer:
                raise SteerRefused("owner_replaced")
            connection = await connect(uri, sock=sock, additional_headers=headers, **options)
            rpc = SteerRpc(connection)
            turn_id = await inspect_steer_target(rpc, args.expected_codex_home, target)
            if await owner() != peer:
                raise SteerRefused("owner_replaced")
            identity = (STEER_SERVER_VERSION, *endpoint, *peer,
                        str(args.expected_codex_home.resolve(strict=True)), target, turn_id)
            if args.steer_mode == "inspect":
                return {"status": "validated", "targetToken": steer_token(identity, steer_token_clock()),
                        "threadId": target, "expectedTurnId": turn_id, "expectedTurnValidated": False}
            require_steer_token(args.target_token, identity)
            if args.dry_run:
                return {"status": "validated", "expectedTurnId": turn_id, "expectedTurnValidated": False}
            if time.monotonic() >= deadline:
                raise SteerRefused("steer_deadline")
            effect["attempted"] = True
            result = await rpc.call("turn/steer", {
                "threadId": target, "expectedTurnId": turn_id,
                "input": [{"type": "text", "text": text}],
            })
            if result.get("turnId") != turn_id:
                raise SteerRefused("rpc_not_confirmed")
            effect["accepted"] = turn_id
            return {"status": "accepted", "expectedTurnId": turn_id, "expectedTurnValidated": True}

        try:
            return await asyncio.wait_for(exchange(), deadline - time.monotonic())
        finally:
            if connection is not None:
                try:
                    await asyncio.wait_for(connection.close(), 0.25)
                except Exception:
                    pass

def cmd_steer(args: argparse.Namespace) -> int:
    deadline = time.monotonic() + STEER_TIMEOUT
    effect = {"attempted": False, "accepted": None}
    interrupted = False
    try:
        if sys.platform not in ("linux", "darwin", "win32") or (
                sys.platform == "linux" and not hasattr(socket, "SO_PEERCRED")):
            raise SteerRefused("steering_platform_unsupported")
        if sys.version_info < (3, 11):
            raise SteerRefused("steering_python_unsupported")
        if sys.platform == "win32":
            if args.loopback_port is None or not 1 <= args.loopback_port <= 65535:
                raise SteerRefused("windows_loopback_port_required")
            for path in (args.codex_bin, args.expected_codex_home, getattr(args, "message_file", None)):
                if path is not None:
                    windows_steer_path(path)
        elif args.app_server_socket is None:
            raise SteerRefused("unix_socket_required")
        if not args.codex_bin.is_absolute():
            raise SteerRefused("absolute_codex_binary_required")
        try:
            connect = steer_connector()
        except ImportError:
            raise SteerRefused("install_steering_extra") from None
        if not args.to.startswith("codex:") or not args.expected_codex_home.is_absolute():
            raise SteerRefused("explicit_codex_target_required")
        try:
            target = str(uuid.UUID(args.to[len("codex:"):]))
        except ValueError:
            raise SteerRefused("explicit_codex_target_required") from None
        if args.to != f"codex:{target}":
            raise SteerRefused("explicit_codex_target_required")
        text = None
        if args.steer_mode == "submit":
            steer_token_issued_at(args.target_token)
            if not args.dry_run:
                if args.message_file is not None:
                    text = steer_file_message(args.message_file)
                elif sys.platform == "win32":
                    raise SteerRefused("windows_message_file_required")
                else:
                    text = read_handoff_stdin(sys.stdin, deadline, time.monotonic, max_bytes=65536)
                try:
                    check_message(text, remote=False)
                except CcPeerError:
                    raise SteerRefused("invalid_message") from None
                if "\x00" in text:
                    raise SteerRefused("invalid_message")
        if time.monotonic() >= deadline:
            raise SteerRefused("steer_deadline")
        result = asyncio.run(run_local_steer(args, target, text, deadline, effect, connect))
    except (Exception, KeyboardInterrupt, asyncio.CancelledError) as error:
        if effect["accepted"]:
            result = {"status": "accepted", "expectedTurnId": effect["accepted"], "expectedTurnValidated": True}
        elif effect["attempted"]:
            result = {"status": "unknown", "reason": "submission_outcome_unknown"}
        else:
            interrupted = (isinstance(error, KeyboardInterrupt)
                           or isinstance(error, HandoffStdinError) and error.exit_code == 130)
            reason = str(error) if isinstance(error, SteerRefused) else "steering_unavailable"
            if isinstance(error, HandoffStdinError):
                reason = error.reason.replace("handoff_", "steer_", 1)
            elif interrupted:
                reason = "steering_interrupted"
            result = {"status": "refused", "reason": reason}
    status = result["status"]
    ok = status in ("validated", "accepted")
    result.update(submitted=None if status == "unknown" else status == "accepted",
                  consumptionConfirmed=False, retryAllowed=False, dryRun=getattr(args, "dry_run", False))
    message = f"Codex steering {status}"
    if "reason" in result:
        message += f" ({result['reason']})"
    if "targetToken" in result:
        message += f"\nTarget token: {result['targetToken']}"
    emit(args.json, result, message, command="steer", host="local", ok=ok)
    return 0 if ok else 130 if interrupted else EXIT_ERROR
