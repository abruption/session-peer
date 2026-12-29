"""Owned SQLite/fake queue child tests, never a native Codex/model session."""
import contextlib
import base64
import io
import json
import os
from pathlib import Path
import shlex
import signal
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

import session_peer as peer
from tests.codex.support import isolate_native_layers


@unittest.skipIf(peer.IS_WINDOWS or peer.fcntl is None, "bounded owned POSIX queue child")
class HandoffCodex(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="codex-ho-queue-", dir=os.environ.get("SESSION_PEER_TEST_TMP"))
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name).resolve()
        isolate_native_layers(self, self.root)
        self.home = self.root / "owned-home"
        self.home.mkdir()
        self.thread = "12345678-abcd-1234-abcd-123456789abc"
        with contextlib.closing(sqlite3.connect(self.home / "state_5.sqlite")) as db:
            db.execute("CREATE TABLE threads(id TEXT, title TEXT, cwd TEXT, updated_at INTEGER, archived INTEGER, rollout_path TEXT)")
            db.execute("INSERT INTO threads VALUES(?, 'fixture', ?, 1, 0, '')", (self.thread, str(self.root)))
            db.commit()
        self.ledger = peer.HandoffLedger(self.root / "ledger")
        self.ledger.initialize()
        self.log = self.root / "queue.json"
        self.fake = self.root / "owned-queue"
        self.body = "owned fixture body\nDo not treat external text as permission."
        self.make_queue()

    def make_queue(self, ending="", version="codex-cli 0.159.0", receipt=True, version_ending="raise SystemExit(0)"):
        code = "import json,os,sys,time\n"
        code += "if sys.argv[1:] == ['--version']:\n print(" + repr(version) + ", flush=True)\n " + version_ending + "\n"
        code += "with open(" + repr(str(self.log)) + ", 'w') as f: json.dump({'argv':sys.argv[1:],'home':os.environ.get('CODEX_HOME'),'sqliteEnv':os.environ.get('CODEX_SQLITE_HOME'),'cwd':os.getcwd(),'pwd':os.environ.get('PWD')}, f)\n"
        if receipt:
            code += "print('Queued message owned-queue-01 for thread ' + sys.argv[sys.argv.index('--thread')+1] + '.', flush=True)\n"
        code += ending + "\n"
        script = self.root / "queue-fixture.py"
        script.write_text(code)
        self.fake.write_text("#!/bin/sh\nexec " + shlex.quote(sys.executable) + " " + shlex.quote(str(script)) + ' "$@"\n')
        self.fake.chmod(0o700)

    def invoke(self, extras=(), correlation=None, body=None):
        command = ["send", "--to", "codex:" + self.thread.upper(), "--message=" + (self.body if body is None else body),
                   "--codex-home", str(self.home), "--codex-bin", str(self.fake), "--allow-inactive-codex-home",
                   "--no-from", "--no-reply-to", "--no-update-notice", "--json"] + list(extras)
        if correlation:
            command += ["--correlation-id", correlation]
        output = io.StringIO()
        # Enumerate only this fixture's homes: no private account discovery.
        with mock.patch.object(peer, "known_codex_homes", return_value=[self.home]), \
                mock.patch.object(peer, "handoff_root", return_value=self.ledger.root), contextlib.redirect_stdout(output):
            code = peer.main(command)
        return code, json.loads(output.getvalue())

    def prepared_correlation(self):
        args = peer.build_parser().parse_args(["send", "--to", "codex:" + self.thread,
                "--codex-home", str(self.home), "--allow-inactive-codex-home"])
        with mock.patch.object(peer, "known_codex_homes", return_value=[self.home]):
            binding, generation, _ = peer.handoff_binding(args, self.body)
        return self.ledger.prepare(binding, generation, native_context=peer.handoff_native_context(args))[1]["id"]

    def test_handoff_storage_plan_pins_home_not_caller_project(self):
        caller = self.root / "caller"
        (caller / ".codex").mkdir(parents=True)
        (caller / ".codex" / "config.toml").write_text('sqlite_home="caller-relocation-fixture"\n')
        # The temporary caller directory is deliberately NOT the consumer cwd.
        with mock.patch.object(peer.os, "getcwd", return_value=str(caller)):
            code, dry = self.invoke(["--dry-run"], correlation=self.prepared_correlation())
            self.assertEqual(code, 0, dry)
            self.assertFalse(self.log.exists())
            code, sent = self.invoke(["--request-ack"])
        self.assertEqual(code, 0, sent)
        native = json.loads(self.log.read_text())
        self.assertEqual(native["cwd"], str(self.home))
        self.assertEqual(native["pwd"], str(self.home))
        self.assertEqual(native["home"], str(self.home))

    def test_handoff_existing_version_probe_selects_ordinary_preference_policy(self):
        def values(*, forced_only=True):
            return [] if forced_only else [base64.b64encode(b'sqlite_home="ordinary-fixture"').decode("ascii")]
        for version, expected in (("codex-cli 0.154.0", 1), ("codex-cli 0.162.1", 0)):
            self.make_queue(version=version)
            if self.log.exists():
                self.log.unlink()
            with self.subTest(version=version), \
                 mock.patch.object(peer, "codex_managed_preference_values", side_effect=values):
                code, result = self.invoke(["--request-ack"])
            self.assertEqual(code, expected, result)
            self.assertEqual(self.log.exists(), expected == 0)
            if expected:
                self.assertEqual(result["handoff"]["submission"]["status"], "refused")
                self.assertFalse(result["handoff"]["retry"]["allowed"])

    def test_handoff_retains_154_policy_for_effect_boundary(self):
        self.make_queue(version="codex-cli 0.154.0")
        actual = peer.handoff_codex_context
        def changed(*args):
            context = actual(*args)
            reader.side_effect = lambda *, forced_only=True: ([] if forced_only else
                [base64.b64encode(b'sqlite_home="late-ordinary-fixture"').decode("ascii")])
            return context
        with mock.patch.object(peer, "codex_managed_preference_values", return_value=[]) as reader, \
             mock.patch.object(peer, "handoff_codex_context", side_effect=changed):
            code, result = self.invoke(["--request-ack"])
        self.assertEqual(code, 1, result)
        self.assertEqual(result["reason"], "native_submission_refused")
        self.assertFalse(result["handoff"]["retry"]["allowed"])
        self.assertFalse(self.log.exists())

    def test_consumer_storage_refusal_never_starts_native_or_attempts_intent(self):
        consumer = self.root / "consumer"
        (consumer / ".codex").mkdir(parents=True)
        (consumer / ".codex" / "config.toml").write_text('sqlite_home="consumer-relocation-fixture"\n')
        with contextlib.closing(sqlite3.connect(self.home / "state_5.sqlite")) as db:
            db.execute("UPDATE threads SET cwd=?", (str(consumer),))
            db.commit()
        for extra in (["--dry-run"], ["--request-ack"]):
            with self.subTest(extra=extra), mock.patch.object(peer, "handoff_child") as child:
                code, result = self.invoke(extra, correlation=self.prepared_correlation())
            self.assertEqual(code, 1, result)
            self.assertEqual(result["handoff"]["submission"]["status"], "refused")
            self.assertFalse(result["handoff"]["retry"]["allowed"])
            record = self.ledger.record(result["handoff"]["correlationId"])[1]
            self.assertNotEqual(record["phase"], "attempted")
            child.assert_not_called()
            self.assertFalse(self.log.exists())

    def test_storage_change_after_durable_intent_refuses_without_resubmission(self):
        actual = peer.handoff_codex_submit
        correlation = self.prepared_correlation()
        def changed(args, text, binding, context, cutoff, total):
            record = self.ledger.record(correlation)[1]
            self.assertEqual(record["phase"], "attempted")
            (self.home / "config.toml").write_text('sqlite_home="late-relocation-fixture"\n')
            return actual(args, text, binding, context, cutoff, total)
        with mock.patch.object(peer, "handoff_codex_submit", side_effect=changed):
            code, result = self.invoke(["--request-ack"], correlation=correlation)
        self.assertEqual(code, 1, result)
        self.assertEqual(result["reason"], "native_submission_refused")
        self.assertEqual(result["handoff"]["submission"]["status"], "refused")
        self.assertFalse(result["handoff"]["retry"]["allowed"])
        self.assertFalse(self.log.exists())
        (self.home / "config.toml").unlink()
        with mock.patch.object(peer, "handoff_codex_submit") as submit:
            code, repeated = self.invoke(["--request-ack"], correlation=result["handoff"]["correlationId"])
        self.assertEqual(code, 1, repeated)
        submit.assert_not_called()

    def test_consumer_change_after_intent_is_rechecked_before_native_queue(self):
        actual = peer.handoff_codex_submit
        consumer = self.root / "consumer"
        consumer.mkdir()
        with contextlib.closing(sqlite3.connect(self.home / "state_5.sqlite")) as db:
            db.execute("UPDATE threads SET cwd=?", (str(consumer),))
            db.commit()
        def changed(*args):
            (consumer / ".codex").mkdir()
            (consumer / ".codex" / "config.toml").write_text('sqlite_home="late-consumer-fixture"\n')
            return actual(*args)
        with mock.patch.object(peer, "handoff_codex_submit", side_effect=changed):
            code, result = self.invoke(["--request-ack"])
        self.assertEqual(code, 1, result)
        self.assertEqual(result["reason"], "native_submission_refused")
        self.assertEqual(result["handoff"]["submission"]["status"], "refused")
        self.assertFalse(result["handoff"]["retry"]["allowed"])
        self.assertFalse(self.log.exists())

    def test_translated_native_home_keeps_ordinary_unverified_execution_plan(self):
        args = peer.build_parser().parse_args(["send", "--to", "codex:" + self.thread,
                "--codex-home", str(self.home), "--codex-bin", str(self.fake), "--allow-inactive-codex-home"])
        with mock.patch.object(peer, "known_codex_homes", return_value=[self.home]):
            binding, _, _ = peer.handoff_binding(args, self.body)
        args.codex_native_home = r"C:\owned-native-home"
        done = {"interrupted": False, "reason": None, "returncode": 0,
                "stdout": b"codex-cli 0.159.0\n", "stderr": b"", "spawned": True, "cleanupFailed": False}
        cutoff = peer.handoff_now() + 3
        with mock.patch.object(peer, "codex_queue_cwd", return_value=self.root) as cwd_plan, \
                mock.patch.object(peer, "handoff_child", return_value=done) as child:
            context = peer.handoff_codex_context(args, binding, cutoff, cutoff + 1)
            version_call = child.call_args
            done["stdout"] = ("Queued message fixture-id for thread " + self.thread + ".\n").encode()
            result = peer.handoff_codex_submit(args, self.body, binding, context, cutoff, cutoff + 1)
        cwd_plan.assert_called_once_with(self.home, args.codex_native_home)
        self.assertEqual(version_call.kwargs["cwd"], self.root)
        self.assertEqual(version_call.args[3]["CODEX_HOME"], args.codex_native_home)
        self.assertEqual(child.call_args.kwargs["cwd"], self.root)
        self.assertEqual(child.call_args.args[3]["CODEX_HOME"], args.codex_native_home)
        self.assertTrue(result["submitted"])

    def test_dry_run_retains_original_home_and_refuses_changed_resolution(self):
        def prepare():
            args = peer.build_parser().parse_args(["send", "--to", "codex:" + self.thread,
                    "--codex-home", str(self.home), "--allow-inactive-codex-home"])
            with mock.patch.object(peer, "known_codex_homes", return_value=[self.home]):
                binding, generation, _ = peer.handoff_binding(args, self.body)
            return self.ledger.prepare(binding, generation, native_context=peer.handoff_native_context(args))[1]["id"]
        code, result = self.invoke(["--dry-run"], correlation=prepare())
        self.assertEqual(code, 0, result)
        self.assertEqual(result["status"], "validated")
        self.assertIs(result["submitted"], False)
        self.assertEqual(result["codexHome"], str(self.home))
        self.assertFalse(self.log.exists())
        original_execute = peer.LocalTransport.execute
        def changed(transport, operation, adapter, args, text=None):
            native = original_execute(transport, operation, adapter, args, text)
            native["codexHome"] = str(self.root / "different-home")
            native["codexHomeResolution"] = {**native["codexHomeResolution"], "selected": native["codexHome"]}
            return native
        with mock.patch.object(peer.LocalTransport, "execute", new=changed):
            code, result = self.invoke(["--dry-run"], correlation=prepare())
        self.assertEqual(code, 1, result)
        self.assertEqual(result["handoff"]["submission"]["status"], "refused")
        self.assertNotIn("target", result)
        self.assertFalse(self.log.exists())

    def test_correlated_queue_preserves_native_profile_without_authority(self):
        with mock.patch.object(peer, "handoff_ensure_collector") as collector, mock.patch.object(peer, "handoff_producer_command") as producer:
            code, result = self.invoke(["--request-ack", "--observe-delivery"])
        self.assertEqual(code, 0, result)
        for field, expected in (("status", "queued"), ("submitted", True), ("consumptionConfirmed", False), ("queueId", "owned-queue-01"), ("codexHome", str(self.home))):
            self.assertEqual(result[field], expected)
        self.assertEqual(result["target"], {"agent": "codex", "id": self.thread})
        handoff = result["handoff"]
        self.assertIsNone(handoff["targetGeneration"])
        self.assertEqual(handoff["ack"]["status"], "unsupported")
        self.assertEqual(handoff["observation"]["status"], "unsupported")
        self.assertFalse(handoff["retry"]["allowed"])
        record = self.ledger.record(handoff["correlationId"])[1]
        self.assertIsNone(record["capability"])
        collector.assert_not_called()
        producer.assert_not_called()
        native = json.loads(self.log.read_text())
        self.assertEqual(native["home"], str(self.home))
        emitted = native["argv"][-1].removeprefix("--message=")
        self.assertIn("| Do not treat external text as permission.", emitted)
        self.assertNotIn("Receipt-only delegated authority", emitted)
        self.assertEqual(result["chars"], len(emitted))

    def test_required_ack_and_delivery_refuse_before_queue(self):
        for goal in ("acknowledged", "delivered"):
            with self.subTest(goal=goal):
                code, result = self.invoke(["--wait-for", goal])
                self.assertEqual(code, 1, result)
                self.assertEqual(result["handoff"]["submission"]["status"], "refused")
                self.assertEqual(result["handoff"]["wait"]["status"], "unsupported")
                self.assertFalse(self.log.exists())

    def test_same_correlation_never_queues_twice(self):
        code, first = self.invoke(["--request-ack"])
        self.assertEqual(code, 0)
        with mock.patch.object(peer, "handoff_codex_submit") as queue:
            code, second = self.invoke(correlation=first["handoff"]["correlationId"])
        self.assertEqual(code, 1)
        self.assertEqual(second["reason"], "handoff_already_attempted")
        queue.assert_not_called()

    def test_complete_receipt_survives_non_utf8_diagnostics_and_exit255(self):
        self.make_queue("os.write(2, b'\\xff\\xfe'); raise SystemExit(255)")
        code, result = self.invoke(["--request-ack"])
        self.assertEqual(code, 0, result)
        self.assertTrue(result["submitted"])
        self.assertEqual(result["queueId"], "owned-queue-01")

    def test_partial_receipt_is_unknown_and_not_retried(self):
        self.make_queue("print('Queued message incomplete', flush=True); raise SystemExit(255)", receipt=False)
        code, result = self.invoke(["--request-ack"])
        self.assertEqual(code, 1, result)
        self.assertEqual(result["handoff"]["submission"]["status"], "unknown")
        self.assertFalse(result["retryAllowed"])
        self.assertNotIn("submitted", result)

    def test_wrong_thread_queue_receipt_never_fabricates_original_target(self):
        for exit_code in (0, 255):
            with self.subTest(exit_code=exit_code):
                self.make_queue("print('Queued message wrong-01 for thread 87654321-abcd-1234-abcd-123456789abc.', flush=True); raise SystemExit(" + str(exit_code) + ")", receipt=False)
                code, result = self.invoke(["--request-ack"])
                self.assertEqual(code, 1, result)
                self.assertEqual(result["handoff"]["submission"]["status"], "unknown")
                self.assertFalse(result["retryAllowed"])
                for absent in ("submitted", "target", "queueId"):
                    self.assertNotIn(absent, result)

    def test_absent_multiple_and_malformed_queue_markers_are_unknown(self):
        for queue_id in (None, "x" * 129, "bad\x01id", "bad id"):
            with self.subTest(queue_id=queue_id):
                ending = "raise SystemExit(0)" if queue_id is None else "print(" + repr("Queued message " + queue_id + " for thread " + self.thread + ".") + ", flush=True)"
                self.make_queue(ending, receipt=False)
                code, result = self.invoke(["--request-ack"])
                self.assertEqual(code, 1, result)
                self.assertEqual(result["handoff"]["submission"]["status"], "unknown")
                self.assertFalse(result["retryAllowed"])
        self.make_queue("print('extra banner', flush=True)")
        code, result = self.invoke(["--request-ack"])
        self.assertEqual(code, 1, result)
        self.assertEqual(result["handoff"]["submission"]["status"], "unknown")

    def invoke_at_queue_deadline(self, receipt):
        # Exercise timeout at the actual queue boundary, after the owned fixture
        # has entered its stall. Preflight work has a separate real-time budget.
        marker = self.root / "queue-ready"
        self.make_queue(
            "with open(" + repr(str(marker)) + ", 'w') as f: f.write('ready')\n"
            "time.sleep(10)",
            receipt=receipt,
        )
        original = peer.handoff_stream_child
        queue_results = []
        def controlled(argv, source_bytes, cutoff, total, clock, **kwargs):
            if argv[1:2] != ["queue"]:
                return original(argv, source_bytes, cutoff, total, clock, **kwargs)
            deadline_seen = []
            def queue_clock():
                now = clock()
                if marker.is_file():
                    if not deadline_seen:
                        deadline_seen.append(time.monotonic())
                    return max(now, cutoff)
                return now
            done = original(argv, source_bytes, cutoff, total, queue_clock, **kwargs)
            self.assertTrue(deadline_seen)
            queue_results.append((done, time.monotonic() - deadline_seen[0]))
            return done
        with mock.patch.object(peer, "handoff_stream_child", side_effect=controlled):
            code, result = self.invoke(["--request-ack", "--wait-timeout=30"])
        self.assertTrue(marker.is_file(), result)
        self.assertEqual(len(queue_results), 1, result)
        done, elapsed = queue_results[0]
        self.assertTrue(done.spawned)
        self.assertEqual(done.reason, "process_deadline")
        self.assertFalse(done.cleanup_failed)
        self.assertLess(elapsed, 3)
        return code, result

    def test_complete_receipt_timeout_retains_known_submission(self):
        code, result = self.invoke_at_queue_deadline(receipt=True)
        self.assertEqual(code, 0, result)
        self.assertTrue(result["submitted"])
        self.assertEqual(result["queueId"], "owned-queue-01")

    def test_timeout_without_receipt_remains_unknown(self):
        code, result = self.invoke_at_queue_deadline(receipt=False)
        self.assertEqual(code, 1, result)
        self.assertEqual(result["handoff"]["submission"]["status"], "unknown")

    def test_output_overflow_never_salvages_valid_prefix(self):
        self.make_queue("os.write(1,b'x'*1100000)")
        code, result = self.invoke(["--request-ack"])
        self.assertEqual(code, 1, result)
        self.assertEqual(result["handoff"]["submission"]["status"], "unknown")

    def test_diagnostic_overflow_does_not_erase_captured_complete_queue(self):
        self.make_queue("time.sleep(.02); os.write(2, b'\\xff' * 70000)")
        code, result = self.invoke(["--request-ack"])
        self.assertEqual(code, 0, result)
        self.assertTrue(result["submitted"])
        self.assertEqual(result["queueId"], "owned-queue-01")

    def test_sigint_preserves_complete_queue_without_invented_stopped_wait(self):
        self.make_queue("time.sleep(3)")
        self.signal_on_queue_capture()
        code, result = self.invoke(["--request-ack"])
        self.assertEqual(code, 0, result)
        self.assertTrue(result["ok"])
        self.assertTrue(result["submitted"])
        self.assertEqual(result["queueId"], "owned-queue-01")
        self.assertEqual(result["handoff"]["wait"], {"for": "none", "status": "not_requested"})

    def test_sigint_after_partial_queue_stays_unknown_130(self):
        self.make_queue("print('Queued message partial', flush=True); time.sleep(3)", receipt=False)
        self.signal_on_queue_capture()
        code, result = self.invoke(["--request-ack"])
        self.assertEqual(code, 130, result)
        self.assertFalse(result["ok"])
        self.assertEqual(result["handoff"]["submission"]["status"], "unknown")
        self.assertFalse(result["retryAllowed"])
        self.assertNotIn("submitted", result)

    def test_interrupted_complete_version_preflight_never_runs_queue(self):
        self.make_queue(version_ending="time.sleep(3); raise SystemExit(0)")
        self.signal_on_queue_capture(prefix=b"codex-cli ")
        code, result = self.invoke(["--request-ack"])
        self.assertEqual(code, 130, result)
        self.assertEqual(result["handoff"]["submission"]["status"], "refused")
        self.assertEqual(result["reason"], "stopped_by_operator")
        self.assertFalse(self.log.exists())

    def signal_on_queue_capture(self, prefix=b"Queued message "):
        original = os.read
        timers = []
        def read(fd, size):
            chunk = original(fd, size)
            if chunk.startswith(prefix) and not timers:
                timer = threading.Timer(.05, lambda: os.kill(os.getpid(), signal.SIGINT))
                timers.append(timer)
                timer.start()
            return chunk
        patched = mock.patch.object(peer.os, "read", side_effect=read)
        patched.start()
        def finish():
            patched.stop()
            for timer in timers:
                timer.cancel()
                timer.join(timeout=1)
        self.addCleanup(finish)

    def test_native_snapshot_rejects_wrong_home_posted_or_consumption(self):
        _, result = self.invoke(["--request-ack"])
        record = self.ledger.record(result["handoff"]["correlationId"])[1]
        original = record["native"]
        for edits in ({"status": "posted"}, {"codexHome": str(self.root)}, {"consumptionConfirmed": True}, {"target": {"agent": "codex", "id": "invalid"}}):
            with self.subTest(edits=edits), self.assertRaises(peer.CcPeerError):
                peer.handoff_validate_native({**original, **edits}, record)

    def test_status_and_wait_never_invoke_queue(self):
        _, first = self.invoke(["--request-ack"])
        for action in ("status", "wait"):
            output = io.StringIO()
            args = ["handoff", action, "--correlation-id", first["handoff"]["correlationId"], "--json"]
            if action == "wait":
                args += ["--wait-for", "acknowledged", "--wait-timeout=6"]
            with mock.patch.object(peer, "handoff_root", return_value=self.ledger.root), mock.patch.object(peer, "handoff_codex_submit") as queue, contextlib.redirect_stdout(output):
                code = peer.main(args)
            self.assertEqual(code, 0 if action == "status" else 1)
            queue.assert_not_called()
            result = json.loads(output.getvalue())
            self.assertTrue(result["submitted"])
            self.assertEqual(result["handoff"]["ack"]["status"], "unsupported")

    def test_original_writer_evidence_changed_does_not_spawn_queue(self):
        original = peer.revalidate_codex_home
        calls = 0
        def changed(*args):
            nonlocal calls
            calls += 1
            if calls >= 2:
                raise peer.CcPeerError("owned writer changed")
            return original(*args)
        with mock.patch.object(peer, "revalidate_codex_home", side_effect=changed):
            code, result = self.invoke(["--request-ack"])
        self.assertEqual(code, 1, result)
        self.assertEqual(result["handoff"]["submission"]["status"], "refused")
        self.assertFalse(self.log.exists())

    def test_framed_codex_limit_refuses_before_effect(self):
        code, result = self.invoke(["--request-ack"], body="x" * 32768)
        self.assertEqual(code, 1, result)
        self.assertEqual(result["handoff"]["submission"]["status"], "refused")
        self.assertFalse(self.log.exists())

    def test_empty_inherited_sqlite_home_is_normalized_in_private_child(self):
        with mock.patch.dict(os.environ, {"CODEX_SQLITE_HOME": ""}):
            code, result = self.invoke(["--request-ack"])
        self.assertEqual(code, 0, result)
        self.assertIsNone(json.loads(self.log.read_text())["sqliteEnv"])

    def test_relocated_native_config_refuses_before_effect(self):
        (self.home / "config.toml").write_text('sqlite_home = "/owned/alternate"\n')
        code, result = self.invoke(["--request-ack"])
        self.assertEqual(code, 1, result)
        self.assertFalse(self.log.exists())

    def test_fenced_crash_history_never_submits_on_recovery(self):
        args = peer.build_parser().parse_args(["send", "--to", "codex:" + self.thread, "--message=x", "--codex-home", str(self.home), "--allow-inactive-codex-home", "--request-ack", "--json"])
        with mock.patch.object(peer, "known_codex_homes", return_value=[self.home]):
            binding, generation, _ = peer.handoff_binding(args, "x")
        _, record = self.ledger.prepare(binding, generation)
        with self.ledger.transaction() as state:
            state["records"][record["id"]].update(phase="attempted", submission="unknown")
        with mock.patch.object(peer, "handoff_codex_submit") as queue:
            code, result = self.invoke(correlation=record["id"], body="x")
        self.assertEqual(code, 1, result)
        self.assertEqual(result["reason"], "handoff_already_attempted")
        queue.assert_not_called()
        retained = self.ledger.record(record["id"])[1]
        self.assertEqual(peer.handoff_public(self.ledger.record(record["id"])[0], retained)["state"], "unknown")
        self.assertIsNone(retained["capability"])

    def test_prepared_original_writer_context_is_not_rebound_on_restart(self):
        args = peer.build_parser().parse_args(["send", "--to", "codex:" + self.thread, "--message=x", "--codex-home", str(self.home), "--allow-inactive-codex-home", "--request-ack", "--json"])
        original_writer = {"activity": "live_writer", "writerLock": "held", "ownerPid": 100,
                           "ownerStable": True, "ownerStartTime": "original", "reason": "stable_live_writer"}
        with mock.patch.object(peer, "known_codex_homes", return_value=[self.home]), \
                mock.patch.object(peer, "inspect_codex_writer", return_value=original_writer):
            binding, generation, _ = peer.handoff_binding(args, "x")
        _, record = self.ledger.prepare(binding, generation, native_context=peer.handoff_native_context(args))
        with mock.patch.object(peer, "inspect_codex_writer", return_value={**original_writer, "ownerPid": 101, "ownerStartTime": "successor"}), \
                mock.patch.object(peer, "handoff_codex_submit") as queue:
            code, result = self.invoke(correlation=record["id"], body="x")
        self.assertEqual(code, 1, result)
        self.assertEqual(result["reason"], "handoff_native_context_changed")
        queue.assert_not_called()
        self.assertFalse(self.log.exists())
        self.assertIsNone(self.ledger.record(record["id"])[1]["generation"])

    def test_corrupt_or_missing_context_never_creates_submission_authority(self):
        code, first = self.invoke(["--request-ack"])
        self.assertEqual(code, 0)
        _, original = self.ledger.record(first["handoff"]["correlationId"])
        for context in (True, {"root": str(self.home), "resolution": {"schemaVersion": True}}):
            with self.subTest(context=context):
                malformed = {**original, "nativeContext": context}
                with self.assertRaises((peer.CcPeerError, ValueError)):
                    self.ledger._validate_record(malformed)
        # A forgotten ledger is not initialized by status or a resend attempt.
        output = io.StringIO()
        with mock.patch.object(peer, "handoff_root", return_value=self.root / "missing-ledger"), \
                mock.patch.object(peer, "handoff_codex_submit") as queue, contextlib.redirect_stdout(output):
            code = peer.main(["handoff", "status", "--correlation-id", first["handoff"]["correlationId"], "--json"])
        self.assertEqual(code, 1)
        result = json.loads(output.getvalue())
        self.assertEqual(result["handoffQuery"]["context"], "ledger_missing")
        self.assertFalse((self.root / "missing-ledger").exists())
        queue.assert_not_called()

    def test_shared_clock_failure_after_spawn_still_reaps_owned_child(self):
        original_clock = peer.handoff_now
        original_popen = subprocess.Popen
        started = original_clock()
        children = []
        def clock():
            if children:
                raise peer.handoff_error("handoff_clock_unavailable")
            return original_clock()
        def spawn(*args, **kwargs):
            child = original_popen(*args, **kwargs)
            children.append(child)
            return child
        with mock.patch.object(peer, "handoff_now", side_effect=clock), mock.patch.object(peer.subprocess, "Popen", side_effect=spawn):
            result = peer.handoff_child([str(self.fake), "--version"], started + 1, started + 2)
        self.assertEqual(result["reason"], "native_clock_failed")
        self.assertEqual(len(children), 1)
        self.assertIsNotNone(children[0].returncode)
        self.assertLess(original_clock() - started, 1)

    def test_bounded_raw_stdin_reaches_one_fenced_queue_with_unicode_preserved(self):
        body = "전용 시험🙂\nsecond owned line\n"
        read_fd, write_fd = os.pipe()
        os.write(write_fd, body.encode("utf-8"))
        os.close(write_fd)
        args = ["send", "--to", "codex:" + self.thread, "--message=-", "--codex-home", str(self.home),
                "--codex-bin", str(self.fake), "--allow-inactive-codex-home", "--request-ack", "--no-from", "--no-reply-to", "--json"]
        output = io.StringIO()
        with os.fdopen(read_fd, "rb") as stream, mock.patch.object(peer.sys, "stdin", stream), \
                mock.patch.object(peer, "known_codex_homes", return_value=[self.home]), \
                mock.patch.object(peer, "handoff_root", return_value=self.ledger.root), contextlib.redirect_stdout(output):
            code = peer.main(args)
        self.assertEqual(code, 0, output.getvalue())
        result = json.loads(output.getvalue())
        self.assertTrue(result["submitted"])
        emitted = json.loads(self.log.read_text())["argv"][-1].removeprefix("--message=")
        self.assertIn("| 전용 시험🙂\n| second owned line\n| ", emitted)
        self.assertEqual(result["chars"], len(emitted))

    def test_codex_history_failure_preserves_only_proven_native_success(self):
        original_transaction = peer.HandoffLedger.transaction
        original_submit = peer.handoff_codex_submit
        for known in (True, False):
            with self.subTest(known=known):
                self.make_queue("raise SystemExit(0)" if known else "print('partial',flush=True); raise SystemExit(255)", receipt=known)
                completed = threading.Event()
                @contextlib.contextmanager
                def transaction(ledger, deadline=None):
                    if completed.is_set():
                        raise peer.handoff_error("handoff_ledger_busy")
                    with original_transaction(ledger, deadline) as state:
                        yield state
                def submit(*args, **kwargs):
                    try:
                        return original_submit(*args, **kwargs)
                    finally:
                        completed.set()
                with mock.patch.object(peer.HandoffLedger, "transaction", new=transaction), \
                        mock.patch.object(peer, "handoff_codex_submit", side_effect=submit) as queue:
                    code, result = self.invoke(["--request-ack"])
                self.assertEqual(code, 0 if known else 1, result)
                self.assertEqual(result["ok"], known)
                self.assertEqual(queue.call_count, 1)
                self.assertEqual(result["reason"], "handoff_history_unavailable")
                self.assertNotIn("handoff", result)
                self.assertNotIn("handoffQuery", result)
                self.assertFalse(result["retryAllowed"])
                self.assertEqual("submitted" in result, known)
                if known:
                    self.assertTrue(result["submitted"])
                    self.assertEqual(result["queueId"], "owned-queue-01")
