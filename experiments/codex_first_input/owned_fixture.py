"""One first-input attempt on an owned native App Server and synthetic provider."""

import argparse
from contextlib import closing, contextmanager
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import selectors
import signal
import sqlite3
import subprocess
import tempfile
import threading
import time
import uuid

from probe import ProbeError as QueueEvidenceError, require_empty_queue, validate_queued_submission


PINNED_VERSION = "codex-cli 0.173.0"
LIMIT = 1024 * 1024


class ProbeError(RuntimeError):
    pass


class Rejected(ProbeError):
    def __init__(self, code, method=None):
        super().__init__(f"native_rejection:{method}:{code}" if method else "native_rejection")
        self.code = code


class Connection:
    def __init__(self, child, selector, deadline):
        self.child = child
        self.selector = selector
        self.deadline = deadline
        self.pending = bytearray()
        self.events = []
        self.sequence = 0

    def write(self, message):
        if time.monotonic() >= self.deadline:
            raise ProbeError("rpc_deadline")
        frame = json.dumps(message).encode("utf-8") + b"\n"
        if len(frame) > 512 or os.write(self.child.stdin.fileno(), frame) != len(frame):
            raise ProbeError("rpc_write_incomplete")

    def read(self):
        while time.monotonic() < self.deadline:
            end = self.pending.find(b"\n")
            if end >= 0:
                message = json.loads(self.pending[:end])
                del self.pending[:end + 1]
                if not isinstance(message, dict):
                    raise ProbeError("malformed_rpc")
                return message
            budget = self.deadline - time.monotonic()
            if budget <= 0 or not self.selector.select(budget):
                break
            if len(self.pending) >= LIMIT:
                raise ProbeError("rpc_frame_limit")
            data = os.read(self.child.stdout.fileno(), min(4096, LIMIT - len(self.pending)))
            if not data:
                raise ProbeError("rpc_closed")
            self.pending.extend(data)
        raise ProbeError("rpc_deadline")

    def call(self, method, params):
        self.sequence += 1
        self.write({"id": self.sequence, "method": method, "params": params})
        while True:
            reply = self.read()
            if "id" not in reply:
                if len(self.events) >= 256:
                    raise ProbeError("event_limit")
                self.events.append(reply)
                continue
            if type(reply["id"]) is not int or reply["id"] != self.sequence:
                raise ProbeError("unexpected_rpc_interaction")
            result, error = reply.get("result"), reply.get("error")
            if isinstance(result, dict) and "error" not in reply:
                return result
            if ("result" not in reply and isinstance(error, dict)
                    and type(error.get("code")) is int and isinstance(error.get("message"), str)):
                raise Rejected(error["code"], method)
            raise ProbeError("malformed_rpc_result")

    def wait_response(self, thread_id, marker):
        def matches(event):
            params = event.get("params", {})
            if not isinstance(params, dict):
                return False
            item = params.get("item", {})
            return (event.get("method") == "item/completed" and params.get("threadId") == thread_id
                    and isinstance(item, dict) and item.get("type") == "agentMessage"
                    and item.get("text") == marker)

        for event in self.events:
            if matches(event):
                return
        while True:
            event = self.read()
            if "id" in event:
                raise ProbeError("unexpected_rpc_interaction")
            if matches(event):
                return


def row_state(database, thread_id):
    if not database.is_file():
        return "database_absent"
    if not all(Path(str(database) + suffix).is_file() for suffix in ("-wal", "-shm")):
        return "sidecars_unavailable"
    try:
        with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True, timeout=1)) as db:
            row = db.execute("SELECT 1 FROM threads WHERE id = ?", (thread_id,)).fetchone()
    except sqlite3.Error:
        return "storage_unreadable"
    return "row_present" if row else "row_absent"


def attest_test_owner(pid, database):
    stores = set()
    for descriptor in (Path("/proc") / str(pid) / "fd").iterdir():
        try:
            path = Path(os.readlink(descriptor))
        except FileNotFoundError:
            continue
        if path.name.startswith("state_") and path.suffix == ".sqlite":
            stores.add(path)
    if stores != {database}:
        raise ProbeError("owned_storage_unverified")


def send_once(client, thread_id, marker):
    if time.monotonic() >= client.deadline:
        return {"submission": "not_attempted", "reason": "rpc_deadline"}
    request_id = str(uuid.uuid4())
    expected_input = [{"type": "text", "text": marker, "text_elements": []}]
    try:
        result = client.call("thread/queue/add", {
            "threadId": thread_id,
            "clientUserMessageId": request_id,
            "input": expected_input,
        })
    except Rejected as error:
        status = {-32601: "method_unavailable", -32602: "invalid_parameters"}.get(error.code, "rejected")
        return {"submission": status,
                "nativeCode": error.code}
    except (OSError, ProbeError, ValueError):
        return {"submission": "unknown"}
    try:
        validate_queued_submission(result, expected_input, request_id)
    except QueueEvidenceError:
        return {"submission": "unknown"}
    return {"submission": "accepted"}


@contextmanager
def provider(input_marker, output_marker):
    received = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            pass

        def do_POST(self):
            self.connection.settimeout(2)
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if self.path != "/v1/responses" or not 0 < size < LIMIT:
                    self.send_error(400)
                    return
                request = json.loads(self.rfile.read(size))
                received.append(input_marker in json.dumps(request.get("input")))
                if received != [True]:
                    self.send_error(400)
                    return
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                for event in (
                    {"type": "response.created", "response": {"id": "fixture-response"}},
                    {"type": "response.output_item.done", "item": {"id": "fixture-message",
                     "type": "message", "role": "assistant",
                     "content": [{"type": "output_text", "text": output_marker}]}},
                    {"type": "response.completed", "response": {"id": "fixture-response",
                     "usage": {"input_tokens": 1, "output_tokens": 1}}},
                ):
                    self.wfile.write(("data: " + json.dumps(event) + "\n\n").encode())
            except (OSError, ValueError):
                return

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield server.server_address[1], received
        finally:
            server.shutdown()
            worker.join(timeout=2)
            if worker.is_alive():
                raise ProbeError("provider_cleanup_failed")


def stop(child):
    # Do not reap the owned leader before signalling its session.
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(child.pid, sig)
        except ProcessLookupError:
            break
        if sig == signal.SIGTERM:
            time.sleep(0.1)
    child.wait(timeout=3)


def version_check(binary, work, environment):
    with selectors.DefaultSelector() as reader:
        child = subprocess.Popen([str(binary), "--version"], cwd=work, env=environment,
                                 stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                 stderr=subprocess.DEVNULL, start_new_session=True)
        try:
            reader.register(child.stdout, selectors.EVENT_READ)
            deadline = time.monotonic() + 5
            output = bytearray()
            while len(output) < 128:
                remaining = deadline - time.monotonic()
                if remaining <= 0 or not reader.select(remaining):
                    raise ProbeError("version_deadline")
                block = os.read(child.stdout.fileno(), 128 - len(output))
                if not block:
                    if output.decode("utf-8").strip() != PINNED_VERSION:
                        raise ProbeError("unsupported_native_version")
                    return
                output.extend(block)
            raise ProbeError("version_output_limit")
        finally:
            try:
                stop(child)
            finally:
                child.stdout.close()


def trial(binary, root, expected_digest=None):
    profile, account, work = (root / key for key in ("profile", "account", "workspace"))
    for path in (profile, account, work):
        path.mkdir(mode=0o700)
    environment = {"PATH": os.defpath, "HOME": str(profile), "CODEX_HOME": str(account), "LANG": "C.UTF-8"}
    with binary.open("rb") as data:
        digest = hashlib.file_digest(data, "sha256").hexdigest()
    if expected_digest is not None and digest != expected_digest:
        raise ProbeError("native_binary_digest_mismatch")
    version_check(binary, work, environment)
    input_marker, output_marker = "fixture-input-" + uuid.uuid4().hex, "fixture-output-" + uuid.uuid4().hex
    with provider(input_marker, output_marker) as (port, received):
        config = f'''model = "gpt-6.1-sol"
model_provider = "local_fixture"
sandbox_mode = "read-only"
approval_policy = "on-request"
[analytics]
enabled = false
[features]
enable_request_compression = false
[model_providers.local_fixture]
name = "local synthetic provider"
base_url = "http://127.0.0.1:{port}/v1"
wire_api = "responses"
requires_openai_auth = false
supports_websockets = false
'''
        (account / "config.toml").write_text(config, encoding="utf-8")
        with selectors.DefaultSelector() as selector:
            child = subprocess.Popen([str(binary), "app-server", "--listen", "stdio://"], cwd=work,
                                     env=environment, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.DEVNULL, start_new_session=True)
            result = {}
            try:
                deadline = time.monotonic() + 20
                selector.register(child.stdout, selectors.EVENT_READ)
                os.set_blocking(child.stdin.fileno(), False)
                client = Connection(child, selector, deadline)
                info = client.call("initialize", {"clientInfo": {"name": "first-input-fixture", "version": "0"},
                                                    "capabilities": {"experimentalApi": True}})
                if info.get("codexHome") != str(account):
                    raise ProbeError("owner_home_mismatch")
                client.write({"method": "initialized"})
                thread = client.call("thread/start", {"cwd": str(work), "ephemeral": False})["thread"]
                thread_id = str(uuid.UUID(thread["id"]))
                loaded = client.call("thread/loaded/list", {})
                if (thread["status"]["type"] != "idle" or thread.get("turns") != []
                        or thread.get("ephemeral") is not False
                        or thread.get("canAcceptDirectInput") is not True
                        or loaded.get("data") != [thread_id] or "nextCursor" not in loaded
                        or loaded["nextCursor"] is not None):
                    raise ProbeError("first_input_precondition_unverified")
                try:
                    require_empty_queue(client.call("thread/queue/list", {"threadId": thread_id, "limit": 1}))
                except QueueEvidenceError as exc:
                    raise ProbeError("queue_unverified") from exc
                database = account / "state_5.sqlite"
                attest_test_owner(child.pid, database)
                before = row_state(database, thread_id)
                if before != "row_absent":
                    result.update(submission="not_attempted", beforeStorage=before)
                    return result
                result = send_once(client, thread_id, input_marker)
                result.update(beforeStorage=before, nativeVersion=PINNED_VERSION, binarySha256=digest)
                if result["submission"] == "accepted":
                    try:
                        client.wait_response(thread_id, output_marker)
                        result["syntheticResponseObserved"] = True
                    except (OSError, ProbeError, ValueError):
                        result["syntheticResponseObserved"] = False
                result["syntheticInputObserved"] = received == [True]
                result["afterStorage"] = row_state(database, thread_id)
                return result
            finally:
                try:
                    stop(child)
                except (OSError, subprocess.SubprocessError):
                    result["cleanupFailed"] = True
                finally:
                    child.stdin.close()
                    child.stdout.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--codex", type=Path, required=True)
    parser.add_argument("--temp-root", type=Path, required=True)
    parser.add_argument("--expect-sha256", help="verify an operator-supplied binary digest before execution")
    args = parser.parse_args()
    try:
        if not Path("/proc/self/fd").is_dir() or not args.codex.is_absolute():
            raise ProbeError("native_linux_binary_required")
        if Path("/etc/codex").exists() or Path("/etc/openai").exists():
            raise ProbeError("system_config_present")
        with tempfile.TemporaryDirectory(prefix="codex-first-input306-", dir=args.temp_root) as scratch:
            result = trial(args.codex.resolve(strict=True), Path(scratch).resolve(), args.expect_sha256)
        print(json.dumps(result))
        succeeded = (result.get("submission") == "accepted" and result.get("syntheticInputObserved")
                     and result.get("syntheticResponseObserved") and result.get("afterStorage") == "row_present"
                     and not result.get("cleanupFailed"))
        return 0 if succeeded else 1
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError, ProbeError) as exc:
        reason = str(exc) if isinstance(exc, ProbeError) else type(exc).__name__
        print(json.dumps({"status": "fixture_failed", "reason": reason}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
