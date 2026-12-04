"""Verify the installed CLI against an owned native App Server and loopback model."""

import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
import time

from websockets.sync.client import connect, unix_connect

from native_fixture import Provider, kill_owned, remaining, wait_with_budget
from steer import Rpc


VERSION = "0.174.0"


def loopback_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def stop_server(process):
    if sys.platform == "win32":
        # This is the Popen handle of the test-owned process. Avoid tree-wide
        # signals by PID on Windows, where the test config runs no tools.
        process.terminate()
        process.wait(timeout=5)
    else:
        kill_owned(process)


@contextmanager
def observer_for(windows, address, bearer, deadline):
    options = {"open_timeout": 2, "close_timeout": 0.25, "proxy": None, "ping_interval": None}
    if windows:
        options["additional_headers"] = {"Authorization": "Bearer " + bearer}
    while True:
        try:
            connection = (connect(f"ws://127.0.0.1:{address}/", **options) if windows
                          else unix_connect(str(address), **options))
            break
        except (ConnectionRefusedError, ConnectionAbortedError, FileNotFoundError):
            time.sleep(remaining(deadline, 0.05))
    with connection:
        rpc = Rpc("/fixture-unused", deadline=deadline, expected_version=VERSION)
        rpc.socket = connection
        rpc.info = rpc.call("initialize", {"clientInfo": {"name": "platform_fixture", "version": "0"},
                                           "capabilities": {"experimentalApi": True}})
        rpc.write({"method": "initialized"})
        yield rpc


def exercise(executable: str, entrypoint: str, root: Path) -> dict:
    deadline = time.monotonic() + 75
    root = root.resolve()
    windows = sys.platform == "win32"
    for name in ("home", "work", "profile", "tmp"):
        (root / name).mkdir(mode=0o700)
    home = root / "home"
    provider = Provider(deadline)
    provider_port = provider.server.server_address[1]
    (home / "config.toml").write_text(f'''model = "gpt-6.1-sol"
model_provider = "local_fixture"
sandbox_mode = "read-only"
approval_policy = "on-request"
[analytics]
enabled = false
[features]
instant_interrupt = true
enable_request_compression = false
plugins = false
plugin_sharing = false
remote_plugin = false
[model_providers.local_fixture]
name = "owned synthetic provider"
base_url = "http://127.0.0.1:{provider_port}/v1"
wire_api = "responses"
requires_openai_auth = false
supports_websockets = false
''', encoding="utf-8")
    env = {"PATH": os.defpath, "HOME": str(root / "profile"), "USERPROFILE": str(root / "profile"),
           "CODEX_HOME": str(home), "TEMP": str(root / "tmp"), "TMP": str(root / "tmp"),
           "TMPDIR": str(root / "tmp"), "LANG": "C.UTF-8"}
    if windows and os.environ.get("SystemRoot"):
        env["SystemRoot"] = os.environ["SystemRoot"]
    token = secrets.token_urlsafe(32)
    if windows:
        address = loopback_port()
        token_file = root / "auth.txt"
        token_file.write_text(token, encoding="ascii")
        server_args = ["--listen", f"ws://127.0.0.1:{address}", "--ws-auth", "capability-token",
                       "--ws-token-file", str(token_file)]
        env["SESSION_PEER_STEER_TOKEN"] = token
        cli_endpoint = ("--loopback-port", str(address))
    else:
        address = root / "app.sock"
        server_args = ["--listen", "unix://" + str(address)]
    server = None
    try:
        server = subprocess.Popen([executable, "app-server", *server_args], cwd=root / "work", env=env,
                                  stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                  stderr=subprocess.DEVNULL, start_new_session=not windows)
        with observer_for(windows, address, token, deadline) as rpc:
            if not windows:
                cli_endpoint = ("--app-server-socket", str(address.resolve(strict=True)))
            target = rpc.call("thread/start", {"cwd": str(root / "work"), "ephemeral": False})["thread"]["id"]
            turn = rpc.call("turn/start", {"threadId": target,
                "input": [{"type": "text", "text": "INITIAL-STEER247 platform fixture"}]})["turn"]["id"]
            rpc.wait_event(lambda event: event.get("method") == "item/agentMessage/delta"
                           and event.get("params", {}).get("delta") == "ORIGINAL-PREFIX")
            flags = [*cli_endpoint, "--expected-codex-home", str(home), "--codex-bin", executable,
                     "--to", "codex:" + target, "--json"]

            def invoke(mode, extra=()):
                done = subprocess.run([entrypoint, "steer", mode, *flags, *extra], env=env,
                    capture_output=True, text=True, timeout=remaining(deadline, 22))
                result = json.loads(done.stdout)
                if done.returncode:
                    raise RuntimeError(f"installed_{mode}:{result.get('reason', 'unknown')}")
                return result

            inspected = invoke("inspect")
            assert inspected["expectedTurnId"] == turn
            args = ("--target-token", inspected["targetToken"])
            assert invoke("submit", args + ("--dry-run",))["submitted"] is False
            message = root / "message.txt"
            message.write_text("UPDATE-STEER247 platform fixture", encoding="utf-8")
            result = invoke("submit", args + ("--message-file", str(message)))
            assert result["submitted"] is True and result["expectedTurnId"] == turn
            before_gate = wait_with_budget(provider.second, 5, deadline)
            provider.release.set()
            rpc.wait_event(lambda event: event.get("method") == "turn/completed"
                           and event.get("params", {}).get("turn", {}).get("id") == turn)
            assert before_gate and provider.requests == [{"newInput": False, "rejectedInput": False},
                                                          {"newInput": True, "rejectedInput": False}]
            return {"inspect": True, "dryRun": True, "accepted": True, "sameTurn": True,
                    "secondRequestBeforeGate": True, "providerRequests": 2}
    finally:
        provider.release.set()
        try:
            if server is not None:
                stop_server(server)
        finally:
            provider.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--codex", type=Path, required=True)
    parser.add_argument("--entrypoint", type=Path, required=True)
    parser.add_argument("--temp-root", type=Path, required=True)
    args = parser.parse_args()
    executable = str(args.codex.resolve(strict=True))
    entrypoint = str(args.entrypoint.resolve(strict=True))
    with tempfile.TemporaryDirectory(prefix="codex-steer-platform-", dir=args.temp_root) as folder:
        result = exercise(executable, entrypoint, Path(folder))
    print(json.dumps(result))


if __name__ == "__main__":
    main()
