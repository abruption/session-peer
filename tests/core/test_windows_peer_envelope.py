"""Windows native peer-envelope regression tests; no live inbox is contacted."""

import base64
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import session_peer as peer


PIPE = r"\\.\pipe\LOCAL\cc-msg-0123456789abcdef0123456789abcdef"


class OwnSessionWindows(unittest.TestCase):
    def test_matches_exported_windows_pipe_path(self):
        rows = [{"pid": 77, "name": "sender", "reachable": True, "socket": PIPE}]
        with mock.patch.dict(os.environ,
                             {"CLAUDE_CODE_MESSAGING_SOCKET": PIPE.upper()}), \
             mock.patch.object(peer, "IS_WINDOWS", True), \
             mock.patch.object(peer, "discover", return_value=rows):
            self.assertEqual(peer.own_session()["name"], "sender")

    def test_still_reads_pid_from_posix_socket(self):
        rows = [{"pid": 4011, "name": "worker", "reachable": True}]
        with mock.patch.dict(os.environ,
                             {"CLAUDE_CODE_MESSAGING_SOCKET": "/tmp/x/4011.sock"}), \
             mock.patch.object(peer, "discover", return_value=rows):
            self.assertEqual(peer.own_session()["name"], "worker")

    def test_odd_posix_socket_does_not_scan_the_registry(self):
        with mock.patch.dict(os.environ,
                             {"CLAUDE_CODE_MESSAGING_SOCKET": "/tmp/pipeline/odd.sock"}), \
             mock.patch.object(peer, "IS_WINDOWS", False), \
             mock.patch.object(peer, "discover") as discover:
            self.assertIsNone(peer.own_session())
        discover.assert_not_called()


class Envelope(unittest.TestCase):
    def test_no_envelope_outside_a_session(self):
        with mock.patch.object(peer, "own_session", return_value=None):
            self.assertEqual(peer.claude_peer_envelope("hello"), "hello")

    def test_wraps_with_uds_address_and_prompting_mode(self):
        session = {"pid": 42, "name": "sender", "socket": PIPE}
        with mock.patch.object(peer, "own_session", return_value=session):
            wrapped = peer.claude_peer_envelope("hello")
        self.assertTrue(wrapped.startswith(
            '<cross-session-message from="uds:' + PIPE))
        self.assertIn('from-name="sender"', wrapped)
        self.assertIn('from-mode="prompting"', wrapped)
        self.assertIn("\nhello\n", wrapped)
        self.assertTrue(wrapped.endswith("</cross-session-message>"))

    def test_sanitizes_quotes_and_brackets_in_the_name(self):
        session = {"pid": 42, "name": 'bad"<name>', "socket": PIPE}
        with mock.patch.object(peer, "own_session", return_value=session):
            wrapped = peer.claude_peer_envelope("hello")
        self.assertIn('from-name="badname"', wrapped)

    def test_no_reply_to_returns_text_unchanged(self):
        # The envelope's from address is itself a reply route; --no-reply-to
        # must not add one.
        session = {"pid": 42, "name": "sender", "socket": PIPE}
        with mock.patch.object(peer, "own_session", return_value=session):
            self.assertEqual(peer.claude_peer_envelope("hello", replyable=False), "hello")


class PipeSubmission(unittest.TestCase):
    TARGET = r"\\.\pipe\LOCAL\cc-msg-target"

    def test_windows_post_socket_wraps_before_pipe_write(self):
        session = {"pid": 42, "name": "sender", "socket": PIPE}
        with mock.patch.object(peer, "IS_WINDOWS", True), \
             mock.patch.object(peer, "own_session", return_value=session), \
             mock.patch.object(peer, "_post_to_pipe") as pipe:
            peer.post_to_socket(self.TARGET, "hello", pid=9, replyable=True)
        piped = pipe.call_args.args[2]
        self.assertIn("<cross-session-message", piped)
        self.assertIn("hello", piped)

    def test_outside_a_session_the_pipe_gets_the_plain_text(self):
        with mock.patch.object(peer, "IS_WINDOWS", True), \
             mock.patch.object(peer, "own_session", return_value=None), \
             mock.patch.object(peer, "_post_to_pipe") as pipe:
            peer.post_to_socket(self.TARGET, "hello", pid=9, replyable=True)
        self.assertEqual(pipe.call_args.args[2], "hello")

    def test_cli_only_adds_native_envelope_when_direct_local_and_opted_in(self):
        sender = {"pid": 42, "name": "sender", "socket": PIPE}
        receiver = {"pid": 9, "name": "target", "socket": self.TARGET, "reachable": True}
        options = ["send", "--to", "target", "--json", "--no-update-notice"]
        ssh_body = "fixture from the original SSH sender"
        cases = (
            (["hello"], "hello", True),
            (["--no-from", "hello"], "hello", False),
            (["--no-reply-to", "hello"], "hello", False),
            (["--b64", base64.b64encode(ssh_body.encode()).decode()], ssh_body, False),
        )
        for argv, body, expect_native_reply in cases:
            with self.subTest(argv=argv), \
                 mock.patch.object(peer, "IS_WINDOWS", True), \
                 mock.patch.object(peer, "discover", return_value=[receiver]), \
                 mock.patch.object(peer, "revalidate_claude_selection"), \
                 mock.patch.object(peer, "sender_identity", return_value=None), \
                 mock.patch.object(peer, "own_session", return_value=sender), \
                 mock.patch.object(peer, "_post_to_pipe") as pipe, \
                 redirect_stdout(io.StringIO()):
                self.assertEqual(peer.main(options + argv), 0)
            delivered = pipe.call_args.args[2]
            self.assertIn(body, delivered)
            self.assertEqual(("uds:" + PIPE) in delivered, expect_native_reply)

    def test_no_reply_to_skips_the_envelope_at_the_pipe(self):
        session = {"pid": 42, "name": "sender", "socket": PIPE}
        with mock.patch.object(peer, "IS_WINDOWS", True), \
             mock.patch.object(peer, "own_session", return_value=session), \
             mock.patch.object(peer, "_post_to_pipe") as pipe:
            peer.post_to_socket(self.TARGET, "hello", pid=9, replyable=False)
        self.assertEqual(pipe.call_args.args[2], "hello")


class ReplyCommand(unittest.TestCase):
    IDENTITY = {"agent": "claude", "id": "sender", "target": "sender", "host": None}

    def test_windows_reply_uses_running_interpreter_not_python3(self):
        with mock.patch.object(peer, "IS_WINDOWS", True):
            line = peer._reply_from_identity(self.IDENTITY, local=True)
        uri = peer.reply_address(self.IDENTITY, local=True)
        self.assertTrue(line.startswith("Reply: "))
        self.assertIn("& '", line)                    # PowerShell call operator
        self.assertIn(peer._powershell_literal(sys.executable), line)
        self.assertFalse(line.startswith("Reply: python3 "))
        self.assertNotIn("shlex", line)
        self.assertIn(" send ", line)
        self.assertIn(f"--to '{uri}'", line)
        self.assertIn("--no-reply-to", line)

    def test_windows_reply_uses_encoded_target(self):
        target = "qa\"ea$st'x ` ’"
        identity = {**self.IDENTITY, "id": target, "target": target}
        with mock.patch.object(peer, "IS_WINDOWS", True):
            line = peer._reply_from_identity(identity, local=True)
        uri = line.split(" --to '", 1)[1].split("'", 1)[0]
        self.assertNotIn('"', uri)
        self.assertEqual(peer.parse_reply_address(uri)["target"], target)

    def test_windows_ssh_reply_uses_the_structured_address(self):
        identity = {**self.IDENTITY, "host": "sender.example"}
        with mock.patch.object(peer, "IS_WINDOWS", True):
            framed = peer.wrap_message("hello", None, False, True, identity=identity)
        self.assertIn("Reply-To: " + peer.reply_address(identity), framed)
        self.assertNotIn("\nReply: ", framed)

    @unittest.skipUnless(sys.platform == "win32", "needs Windows native argv")
    def test_generated_reply_passes_one_target_and_separate_opt_out_to_python(self):
        shells = [path for name in ("powershell.exe", "pwsh.exe") if (path := shutil.which(name))]
        if not shells:
            self.skipTest("PowerShell is unavailable")
        target = "qa\"ea$st'x ` ’"
        identity = {**self.IDENTITY, "id": target, "target": target}
        with tempfile.TemporaryDirectory() as directory:
            probe = Path(directory) / "argv probe's.py"
            probe.write_text("import json, sys\nprint(json.dumps(sys.argv[1:]))\n", encoding="utf-8")
            with mock.patch.object(peer, "__file__", str(probe)):
                line = peer._reply_from_identity(identity, local=True)
            command = base64.b64encode(line[len("Reply: "):].encode("utf-16-le")).decode("ascii")
            expected = ["send", "--to", peer.reply_address(identity, local=True), "--no-reply-to"]
            for shell in shells:
                with self.subTest(shell=shell):
                    result = subprocess.run(
                        [shell, "-NoProfile", "-NonInteractive", "-EncodedCommand", command],
                        capture_output=True, text=True, timeout=20, check=True,
                    )
                    argv = json.loads(result.stdout)
                    self.assertEqual(argv, expected)
                    self.assertEqual(peer.parse_reply_address(argv[2])["target"], target)

    def test_posix_reply_keeps_the_python3_form(self):
        with mock.patch.object(peer, "IS_WINDOWS", False):
            line = peer._reply_from_identity(self.IDENTITY, local=True)
        self.assertIn("python3", line)


if __name__ == "__main__":
    unittest.main()
