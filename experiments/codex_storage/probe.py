"""Measure startup-held Codex storage in an owned Linux App Server fixture."""

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import selectors
import signal
import stat
import subprocess
import tempfile
import time


VERSION = "codex-cli 0.173.0"
STATE_FILE = re.compile(r"state_[0-9]+\.sqlite")
MAX_FRAME = 1024 * 1024


class ProbeError(RuntimeError):
    pass


class MetadataClient:
    def __init__(self, process, reader, deadline):
        self.process = process
        self.reader = reader
        self.deadline = deadline
        self.buffer = bytearray()
        self.sequence = 0

    def write(self, frame):
        wire = json.dumps(frame).encode("utf-8") + b"\n"
        self.process.stdin.write(wire)
        self.process.stdin.flush()

    def call(self, method, params):
        self.sequence += 1
        self.write({"id": self.sequence, "method": method, "params": params})
        while True:
            remaining = self.deadline - time.monotonic()
            if remaining <= 0:
                raise ProbeError("metadata_deadline")
            boundary = self.buffer.find(b"\n")
            if boundary >= 0:
                frame = json.loads(self.buffer[:boundary])
                del self.buffer[:boundary + 1]
                if not isinstance(frame, dict):
                    raise ProbeError("invalid_metadata_frame")
                if "id" not in frame:
                    continue
                if type(frame["id"]) is not int or frame["id"] != self.sequence:
                    raise ProbeError("unexpected_server_request")
                if not isinstance(frame.get("result"), dict) or "error" in frame:
                    raise ProbeError("metadata_request_failed")
                return frame["result"]
            if len(self.buffer) >= MAX_FRAME or not self.reader.select(remaining):
                raise ProbeError("metadata_frame_unavailable")
            chunk = os.read(self.process.stdout.fileno(), min(4096, MAX_FRAME - len(self.buffer)))
            if not chunk:
                raise ProbeError("server_closed")
            self.buffer.extend(chunk)


def child_env(os_profile, account):
    # These are child-only paths. Never source the caller's profile or credentials.
    return {"PATH": os.defpath, "HOME": str(os_profile), "CODEX_HOME": str(account),
            "LANG": "C.UTF-8"}


def stop_owner(process):
    # The leader remains unreaped until both group signals have been attempted.
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(process.pid, sig)
        except ProcessLookupError:
            break
        if sig == signal.SIGTERM:
            time.sleep(0.1)
    process.wait(timeout=3)


def capture_version(executable, root):
    with selectors.DefaultSelector() as reader:
        process = subprocess.Popen(
            [str(executable), "--version"], cwd=root, env=child_env(root, root),
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, start_new_session=True,
        )
        try:
            reader.register(process.stdout, selectors.EVENT_READ)
            deadline = time.monotonic() + 5
            output = bytearray()
            while len(output) < 128:
                remaining = deadline - time.monotonic()
                if remaining <= 0 or not reader.select(remaining):
                    raise ProbeError("version_deadline")
                block = os.read(process.stdout.fileno(), 128 - len(output))
                if not block:
                    return output.decode("utf-8").strip()
                output.extend(block)
            raise ProbeError("version_output_limit")
        finally:
            try:
                stop_owner(process)
            finally:
                process.stdout.close()


def private_root(path):
    root = path.resolve(strict=True)
    info = root.stat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ProbeError("private_scratch_required")
    if any((ancestor / marker).exists() or (ancestor / marker).is_symlink()
           for ancestor in (root, *root.parents) for marker in (".git", ".codex")):
        raise ProbeError("scratch_has_project_configuration")
    return root


@contextmanager
def owner(executable, case, env, account):
    with selectors.DefaultSelector() as reader:
        process = subprocess.Popen(
            [str(executable), "app-server", "--listen", "stdio://"], cwd=case,
            env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, start_new_session=True,
        )
        try:
            reader.register(process.stdout, selectors.EVENT_READ)
            client = MetadataClient(process, reader, time.monotonic() + 12)
            info = client.call("initialize", {"clientInfo": {"name": "storage-probe", "version": "0"}})
            if info.get("codexHome") != str(account):
                raise ProbeError("owner_account_mismatch")
            client.write({"method": "initialized"})
            yield process.pid, client
        finally:
            try:
                stop_owner(process)
            finally:
                process.stdin.close()
                process.stdout.close()


def opened_store(pid, labels):
    stores = {}
    for fd in (Path("/proc") / str(pid) / "fd").iterdir():
        try:
            target = Path(os.readlink(fd))
            if not STATE_FILE.fullmatch(target.name):
                continue
            if target.parent not in labels:
                raise ProbeError("state_db_outside_fixture")
            identity = fd.stat()
            if Path(os.readlink(fd)) != target:
                raise ProbeError("state_db_sample_changed")
        except FileNotFoundError:
            continue
        stores[(identity.st_dev, identity.st_ino)] = labels[target.parent]
    if len(stores) != 1:
        raise ProbeError("state_db_absent_or_ambiguous")
    return next(iter(stores.values()))


def sample(pid, client, labels):
    config = client.call("config/read", {"includeLayers": False}).get("config")
    if not isinstance(config, dict):
        raise ProbeError("config_unavailable")
    readback = config.get("sqlite_home")
    if readback is None:
        configured = None
    elif isinstance(readback, str) and Path(readback) in labels:
        configured = labels[Path(readback)]
    else:
        raise ProbeError("unexpected_configured_store")
    return {"openDatabase": opened_store(pid, labels), "configRead": configured}


def measure(executable, case, mode):
    os_profile, account, first, second = (case / name for name in ("profile", "account", "a", "b"))
    for folder in (os_profile, account, first, second):
        folder.mkdir()
    config = account / "config.toml"
    labels = {account: "default", first: "A", second: "B"}
    env = child_env(os_profile, account)

    def set_storage(target):
        setting = "" if target is None else f"sqlite_home = {json.dumps(str(target))}\n"
        config.write_text(setting + "[analytics]\nenabled = false\n", encoding="utf-8")

    if mode in ("environment", "environment-and-config"):
        env["CODEX_SQLITE_HOME"] = str(first)
    target = {"environment-and-config": second, "reload": first}.get(mode)
    set_storage(target)
    with owner(executable, case, env, account) as (pid, client):
        before = sample(pid, client, labels)
        if mode != "reload":
            return before
        set_storage(second)
        after = sample(pid, client, labels)
    with owner(executable, case, env, account) as (pid, client):
        restarted = sample(pid, client, labels)
    return {"before": before, "after": after, "restart": restarted}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--codex", type=Path, required=True, help="absolute path to the native binary")
    parser.add_argument("--temp-root", type=Path, required=True, help="operator-owned scratch root")
    parser.add_argument("--expect-sha256", help="verify an operator-supplied binary digest before execution")
    args = parser.parse_args()
    try:
        if not Path("/proc/self/fd").is_dir() or not args.codex.is_absolute():
            raise ProbeError("native_linux_binary_required")
        if Path("/etc/codex").exists() or Path("/etc/openai").exists():
            raise ProbeError("system_config_present")
        executable = args.codex.resolve(strict=True)
        scratch_root = private_root(args.temp_root)
        with executable.open("rb") as binary:
            digest = hashlib.file_digest(binary, "sha256").hexdigest()
        if args.expect_sha256 is not None and args.expect_sha256 != digest:
            raise ProbeError("native_binary_digest_mismatch")
        with tempfile.TemporaryDirectory(prefix="codex-storage268-", dir=scratch_root) as scratch:
            root = Path(scratch).resolve()
            case_root = root / "cases"
            case_root.mkdir()
            version = capture_version(executable, root)
            if version != VERSION:
                raise ProbeError("unsupported_native_version")
            print(json.dumps({"nativeVersion": version, "binarySha256": digest}), flush=True)
            for mode in ("default", "environment", "environment-and-config", "reload"):
                case = case_root / mode
                case.mkdir(mode=0o700)
                print(json.dumps({"case": mode, "measurement": measure(executable, case, mode)}), flush=True)
    except (OSError, ValueError, subprocess.SubprocessError, ProbeError) as exc:
        reason = str(exc) if isinstance(exc, ProbeError) else type(exc).__name__
        parser.exit(1, f"storage probe failed: {reason}\n")


if __name__ == "__main__":
    main()
