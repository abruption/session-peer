from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest import mock

from owned_fixture import ProbeError, Rejected, row_state, send_once


class FirstInputEvidence(unittest.TestCase):
    def test_live_fixture_distinguishes_a_missing_database_from_a_missing_row(self):
        with tempfile.TemporaryDirectory(prefix="codex-first-input-test-") as scratch:
            database = Path(scratch) / "state_5.sqlite"
            self.assertEqual(row_state(database, "thread"), "database_absent")
            with closing(sqlite3.connect(database)) as writer:
                self.assertEqual(row_state(database, "thread"), "sidecars_unavailable")
                writer.execute("PRAGMA journal_mode=WAL")
                writer.execute("CREATE TABLE unrelated (id INTEGER)")
                self.assertEqual(row_state(database, "thread"), "storage_unreadable")
                writer.execute("CREATE TABLE threads (id TEXT PRIMARY KEY)")
                self.assertEqual(row_state(database, "thread"), "row_absent")
                writer.execute("INSERT INTO threads VALUES (?)", ("thread",))
                writer.commit()
                self.assertEqual(row_state(database, "thread"), "row_present")

    def test_accepted_queue_response_must_echo_the_request_id(self):
        def call(method, params):
            self.assertEqual(method, "thread/queue/add")
            self.assertEqual(params["threadId"], "fixture-thread")
            self.assertEqual(params["input"], [{"type": "text", "text": "fixture", "text_elements": []}])
            return {"queuedSubmission": {"id": "queue", "clientUserMessageId": params["clientUserMessageId"], "input": params["input"]}}

        client = mock.Mock(deadline=float("inf"))
        client.call.side_effect = call
        self.assertEqual(send_once(client, "fixture-thread", "fixture"), {"submission": "accepted"})
        client.call.assert_called_once()

    def test_unknown_and_rejection_are_never_retried(self):
        outcomes = (
            (ProbeError("rpc_closed"), "unknown"),
            (Rejected(-32601), "method_unavailable"),
            (Rejected(-32602), "invalid_parameters"),
            (Rejected(-32600), "rejected"),
        )
        for error, status in outcomes:
            with self.subTest(status=status):
                client = mock.Mock(deadline=float("inf"))
                client.call.side_effect = error
                self.assertEqual(send_once(client, "fixture-thread", "fixture")["submission"], status)
                client.call.assert_called_once()

    def test_mismatched_queue_response_is_unknown(self):
        client = mock.Mock(deadline=float("inf"))
        client.call.side_effect = lambda method, params: {
            "queuedSubmission": {"id": "queue", "clientUserMessageId": "other", "input": params["input"]}
        }
        self.assertEqual(send_once(client, "fixture-thread", "fixture"), {"submission": "unknown"})
        client.call.assert_called_once()

    def test_expired_deadline_prevents_queue_attempt(self):
        client = mock.Mock(deadline=0)
        result = send_once(client, "fixture-thread", "fixture")
        self.assertEqual(result["submission"], "not_attempted")
        client.call.assert_not_called()


if __name__ == "__main__":
    unittest.main()
