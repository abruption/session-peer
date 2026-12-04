import asyncio
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path, PureWindowsPath
import socket
import sys
import tempfile
import unittest
from unittest import mock

import session_peer as peer


TARGET = "00000000-0000-4000-8000-000000000001"
FLAGS = [
    "--app-server-socket", "/private/example.sock",
    "--expected-codex-home", "/private/example-home",
    "--codex-bin", "/private/codex", "--to", f"codex:{TARGET}", "--json",
]


class SteeringToken(unittest.TestCase):
    def test_token_checks_binding_and_expiry(self):
        identity = ("fixture-server", "fixture-turn")
        replacement = ("restarted-server", "fixture-turn")
        token = peer.steer_token(identity, 1)
        with mock.patch.object(peer, "steer_token_clock", return_value=2):
            peer.require_steer_token(token, identity)
            with self.assertRaisesRegex(peer.SteerRefused, "steer_target_changed"):
                peer.require_steer_token(token, replacement)
        with mock.patch.object(peer, "steer_token_clock", return_value=peer.STEER_TOKEN_LIFETIME_NS + 1):
            with self.assertRaisesRegex(peer.SteerRefused, "target_token_expired"):
                peer.require_steer_token(token, identity)


class SteeringProtocol(unittest.IsolatedAsyncioTestCase):
    async def test_tuple_bound_to_metadata_only_active_turn(self):
        with tempfile.TemporaryDirectory() as root:
            home = Path(root).resolve()
            replies = [
                {"codexHome": str(home), "userAgent": "fixture/0.174.0"},
                {"data": [TARGET], "nextCursor": None},
                {"thread": {"id": TARGET, "ephemeral": False, "canAcceptDirectInput": True,
                            "status": {"type": "active", "activeFlags": []}}},
                {"data": [{"id": "turn-a", "status": "inProgress", "itemsView": "notLoaded", "items": []}]},
                {"data": [], "nextCursor": "next"},
                {"data": [{"name": "instant_interrupt", "enabled": True}], "nextCursor": None},
            ]
            stages = (("items", [{}]), ("itemsView", "full"), ("status", "completed"))
            rpc = mock.Mock(connection=mock.Mock(send=mock.AsyncMock()), call=mock.AsyncMock(side_effect=replies))
            self.assertEqual(await peer.inspect_steer_target(rpc, home, TARGET), "turn-a")
            turn_call = rpc.call.await_args_list[3]
            self.assertEqual(turn_call.args, ("thread/turns/list", {
                "threadId": TARGET, "limit": 2, "sortDirection": "desc", "itemsView": "notLoaded",
            }))
            self.assertEqual(rpc.call.await_args.args, ("experimentalFeature/list", {
                "threadId": TARGET, "limit": 100, "cursor": "next",
            }))
            for key, value in stages:
                bad_turn = dict(replies[3]["data"][0], **{key: value})
                bad = mock.Mock(connection=rpc.connection,
                                call=mock.AsyncMock(side_effect=[*replies[:3], {"data": [bad_turn]}]))
                with self.subTest(key=key), self.assertRaisesRegex(peer.SteerRefused, "active_turn_unverified"):
                    await peer.inspect_steer_target(bad, home, TARGET)

    async def test_unexpected_native_request_is_never_answered(self):
        connection = mock.Mock(
            send=mock.AsyncMock(),
            recv=mock.AsyncMock(return_value=json.dumps(
                {"id": 1, "method": "item/commandExecution/requestApproval"})),
        )
        with self.assertRaisesRegex(peer.SteerRefused, "unexpected_rpc_interaction"):
            await peer.SteerRpc(connection).call("turn/steer", {})
        connection.send.assert_awaited_once()

    async def test_inventory_rejects_repeated_cursor(self):
        rpc = mock.Mock(call=mock.AsyncMock(return_value={"data": [], "nextCursor": "repeat"}))
        with self.assertRaisesRegex(peer.SteerRefused, "invalid_steer_inventory"):
            await peer.steer_inventory(rpc, "thread/loaded/list", {})
        self.assertEqual(rpc.call.await_count, 2)


class SteeringCommand(unittest.TestCase):
    def invoke(self, argv):
        output = io.StringIO()
        with redirect_stdout(output):
            code = peer.main(argv)
        return code, json.loads(output.getvalue())

    def test_unsupported_platform_refuses_before_connect(self):
        with mock.patch.object(peer.sys, "platform", "freebsd"), mock.patch.object(peer, "run_local_steer") as run:
            code, result = self.invoke(["steer", "inspect", *FLAGS])
        run.assert_not_called()
        self.assertEqual(code, 1)
        self.assertEqual(result["reason"], "steering_platform_unsupported")
        self.assertIs(result["submitted"], False)

    @unittest.skipUnless(sys.version_info >= (3, 11), "steering Python baseline")
    def test_windows_needs_loopback_port_before_connect(self):
        with mock.patch.object(peer.sys, "platform", "win32"), \
                mock.patch.object(peer, "run_local_steer") as run:
            code, result = self.invoke(["steer", "inspect", *FLAGS])
        run.assert_not_called()
        self.assertEqual(code, 1)
        self.assertEqual(result["reason"], "windows_loopback_port_required")

    def test_steering_message_file_requires_bounded_utf8(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "message.txt"
            path.write_bytes("fixture\n".encode("utf-8"))
            self.assertEqual(peer.steer_file_message(path), "fixture\n")
            path.write_bytes(b"x" * 65537)
            with self.assertRaisesRegex(peer.SteerRefused, "message_file_too_large"):
                peer.steer_file_message(path)

    def test_windows_rejects_unc_and_device_paths_before_inspection(self):
        for path in (r"\\server\share\codex.exe", r"\\?\C:\codex.exe", r"\\.\pipe\codex"):
            with self.subTest(path=path), self.assertRaisesRegex(peer.SteerRefused, "windows_local_path_required"):
                peer.windows_steer_path(PureWindowsPath(path))

    def test_connected_websocket_never_follows_redirects(self):
        try:
            connect = peer.steer_connector()
        except ImportError:
            self.skipTest("steering extra unavailable")
        incoming = RuntimeError("unexpected redirect")
        connection = connect("ws://127.0.0.1:1/", proxy=None)
        self.assertIs(connection.process_redirect(incoming), incoming)

    def test_older_python_refuses_before_optional_import(self):
        with mock.patch.object(peer.sys, "platform", "linux"), \
             mock.patch.object(peer.socket, "SO_PEERCRED", 17, create=True), \
             mock.patch.object(peer.sys, "version_info", (3, 10)), \
             mock.patch.object(peer, "steer_connector") as load:
            code, result = self.invoke(["steer", "inspect", *FLAGS])
        load.assert_not_called()
        self.assertEqual(code, 1)
        self.assertEqual(result["reason"], "steering_python_unsupported")

    @unittest.skipUnless(sys.platform == "linux" and sys.version_info >= (3, 11),
                         "Linux steering entry point")
    def test_effect_state_is_reported_without_retry_or_raw_error(self):
        async def run(args, target, text, deadline, effect, connect):
            effect["attempted"] = True
            effect["accepted"] = "turn-a" if accepted else None
            raise asyncio.CancelledError("private native transport output")

        for accepted, status, submission in ((False, "unknown", None), (True, "accepted", True)):
            token = peer.steer_token(("fixture",), peer.steer_token_clock())
            with mock.patch.object(peer, "steer_connector"), \
                 mock.patch.object(peer, "read_handoff_stdin", return_value="synthetic fixture"), \
                 mock.patch.object(peer, "run_local_steer", side_effect=run) as native:
                code, result = self.invoke(["steer", "submit", "--target-token", token, "--stdin", *FLAGS])
            with self.subTest(status=status):
                native.assert_awaited_once()
                self.assertEqual(code, 0 if accepted else 1)
                self.assertEqual(result["status"], status)
                self.assertIs(result["submitted"], submission)
                self.assertIs(result["consumptionConfirmed"], False)
                self.assertIs(result["retryAllowed"], False)
                self.assertNotIn("private", json.dumps(result))


@unittest.skipUnless(sys.platform == "linux", "Linux peer credentials and procfs")
class SteeringOwner(unittest.TestCase):
    def test_socket_path_must_be_direct_and_private(self):
        with tempfile.TemporaryDirectory(prefix="codex-steering-") as root, \
                socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
            directory = Path(root).resolve()
            addr = directory / "app.sock"
            sock.bind(str(addr))
            addr.chmod(0o600)
            self.assertEqual(peer.local_steer_socket(addr), (addr.stat().st_dev, addr.stat().st_ino))
            alias = directory / "alias.sock"
            alias.symlink_to(addr)
            with self.assertRaisesRegex(peer.SteerRefused, "owned_private_socket_required"):
                peer.local_steer_socket(alias)
            addr.chmod(0o666)
            with self.assertRaisesRegex(peer.SteerRefused, "owned_private_socket_required"):
                peer.local_steer_socket(addr)

    def test_socket_peer_must_run_the_selected_executable(self):
        left, right = socket.socketpair()
        with left, right:
            proof = peer.local_steer_peer(left, Path(sys.executable).resolve())
            self.assertEqual(proof[1], os.getpid())
            with tempfile.NamedTemporaryFile() as other:
                with self.assertRaisesRegex(peer.SteerRefused, "server_executable_mismatch"):
                    peer.local_steer_peer(left, Path(other.name))


if __name__ == "__main__":
    unittest.main()
