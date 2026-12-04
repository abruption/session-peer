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
        sub.add_argument("--app-server-socket", required=True, type=Path)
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
        public_tmp = (directory == Path("/tmp") and directory != path.parent and info.st_uid == 0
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
        process = await asyncio.create_subprocess_exec(
            f"/proc/self/fd/{fd}", "--version", pass_fds=(fd,), cwd=profile,
            env={"PATH": os.defpath, "HOME": profile, "CODEX_HOME": profile},
            stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )
        try:
            try:
                await process.stdout.readexactly(128)
            except asyncio.IncompleteReadError as output:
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
    return time.clock_gettime_ns(time.CLOCK_BOOTTIME)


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
    if (not isinstance(native_home, str) or not Path(native_home).is_absolute()
            or Path(native_home).resolve(strict=True) != home.resolve(strict=True)):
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
    return connect


async def run_local_steer(args, target, text, deadline, effect, connect):
    before = local_steer_socket(args.app_server_socket)
    connection = None
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
        sock.setblocking(False)

        async def exchange():
            nonlocal connection
            await asyncio.get_running_loop().sock_connect(sock, str(args.app_server_socket))
            peer = local_steer_peer(sock, args.codex_bin)
            if local_steer_socket(args.app_server_socket) != before:
                raise SteerRefused("socket_replaced")
            await verify_steer_binary(args.codex_bin, peer)
            connection = await connect("ws://localhost/", sock=sock, proxy=None, ping_interval=None,
                                       compression=None, close_timeout=0.25, open_timeout=5,
                                       max_size=STEER_SOCKET_FRAME_LIMIT)
            rpc = SteerRpc(connection)
            turn_id = await inspect_steer_target(rpc, args.expected_codex_home, target)
            if (local_steer_socket(args.app_server_socket) != before
                    or local_steer_peer(sock, args.codex_bin) != peer):
                raise SteerRefused("owner_replaced")
            identity = (STEER_SERVER_VERSION, *before, *peer, str(args.app_server_socket),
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
        if sys.platform != "linux" or not hasattr(socket, "SO_PEERCRED"):
            raise SteerRefused("steering_platform_unsupported")
        if sys.version_info < (3, 11):
            raise SteerRefused("steering_python_unsupported")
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
