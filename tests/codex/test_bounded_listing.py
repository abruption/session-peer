"""Source bounds use owned multi-home SQLite data, never native sessions."""
import argparse
import contextlib
import io
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest import mock

import session_peer as peer
from tests.codex.support import isolate_native_layers


class BoundedListing(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="codex-bounded-list-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        isolate_native_layers(self, self.root)
        for patcher in (mock.patch.object(Path, "home", return_value=self.root),
                        mock.patch.dict(os.environ)):
            patcher.start()
            self.addCleanup(patcher.stop)
        os.environ.pop("CODEX_HOME", None)
        os.environ.pop("SESSION_PEER_CODEX_HOMES", None)
        self.args = argparse.Namespace(agent="codex", codex_home=None, all=False,
                                       codex_source_limit=3)

    def database(self, name, rows, *, collation="BINARY", encoding="UTF-8"):
        home = self.root / name
        home.mkdir()
        with contextlib.closing(sqlite3.connect(home / "state_5.sqlite")) as connection:
            connection.execute(f"PRAGMA encoding='{encoding}'")
            connection.execute(f"CREATE TABLE threads (id TEXT COLLATE {collation}, title TEXT, "
                               "cwd TEXT, updated_at, archived INTEGER, rollout_path TEXT)")
            connection.executemany("INSERT INTO threads VALUES (?, 'saved', '/project', ?, ?, '/unused')", rows)
            connection.commit()
        return home

    def listing(self):
        return peer.collect_listing(self.args)

    def test_global_prefix_matches_full_order_ties_aliases_and_same_id_different_homes(self):
        first = self.database(".codex", [("z", 3, 0), ("same", 8, 0), ("a", 8, 0), ("hidden", 20, 1)])
        second = self.database("extra", [("same", 8, 0), ("b", 8, 0), ("old", 1, 0)])
        alias = self.root / "alias"
        try:
            alias.symlink_to(first, target_is_directory=True)
        except OSError:
            self.skipTest("symlinks unavailable")
        os.environ["CODEX_HOME"] = str(alias)
        os.environ["SESSION_PEER_CODEX_HOMES"] = json.dumps([str(second), str(first), str(alias)])
        self.args.codex_source_limit = None
        full = self.listing()
        self.assertEqual(len(full["sessions"]), 6)
        self.assertNotIn("truncated", full["discovery"]["codex"])
        for limit in (1, 3, 5, 6, 7):
            self.args.codex_source_limit = limit
            with self.subTest(limit=limit):
                bounded = self.listing()
                self.assertTrue(bounded["ok"])
                self.assertEqual(bounded["sessions"], full["sessions"][:limit + 1])
                info = bounded["discovery"]["codex"]
                self.assertEqual(info["truncated"], len(full["sessions"]) > limit)
                self.assertEqual(len(info["homes"]), 2)
                self.assertEqual(info["homes"][0]["sources"], ["default", "environment", "configured"])
        self.assertEqual(sum(row["id"] == "same" for row in bounded["sessions"]), 2)
        self.args.all = True
        self.assertEqual(self.listing()["sessions"][0]["id"], "hidden")

    def test_binary_id_collation_and_exact_mixed_sqlite_numeric_order(self):
        home = self.database(".codex", [
            ("a", 7, 0), ("Z", 7, 0), ("A", 7, 0), ("é", 7, 0),
            ("z-larger-int", 9007199254740993, 0),
            ("a-smaller-real", 9007199254740992.0, 0),
            ("fraction", 7.5, 0)], collation="NOCASE")
        self.args.codex_home = str(home)
        self.args.codex_source_limit = 6
        before = (home / "state_5.sqlite").read_bytes()
        result = self.listing()
        self.assertTrue(result["ok"])
        self.assertEqual([row["id"] for row in result["sessions"]],
                         ["z-larger-int", "a-smaller-real", "fraction", "A", "Z", "a", "é"])
        self.assertEqual(before, (home / "state_5.sqlite").read_bytes())

    def test_rtrim_whitespace_id_is_not_misclassified_as_empty(self):
        self.database(".codex", [("   ", 10, 0), ("saved", 5, 0)], collation="RTRIM")
        self.args.codex_source_limit = None
        expected = self.listing()
        self.assertTrue(expected["ok"])
        self.args.codex_source_limit = 1
        bounded = self.listing()
        self.assertTrue(bounded["ok"])
        self.assertEqual(bounded["sessions"], expected["sessions"])
        self.assertEqual(bounded["sessions"][0]["id"], "   ")

    def test_invalid_metadata_outside_window_and_unreadable_db_keep_healthy_rows(self):
        self.database(".codex", [("good", 100, 0)])
        for identifier, timestamp in (("bad", "not-numeric"), ("", -100), (None, -100), (b"blob", -100)):
            with self.subTest(identifier=identifier, timestamp=timestamp):
                bad = self.database("bad", [(str(i), 100 - i, 0) for i in range(8)] + [(identifier, timestamp, 0)])
                os.environ["SESSION_PEER_CODEX_HOMES"] = json.dumps([str(bad)])
                result = self.listing()
                self.assertFalse(result["ok"])
                self.assertEqual([row["id"] for row in result["sessions"]], ["good"])
                self.assertEqual(result["discovery"]["codex"]["homes"][1]["status"], "error")
                (bad / "state_5.sqlite").unlink()
                bad.rmdir()
        corrupt = self.root / "corrupt"
        corrupt.mkdir()
        (corrupt / "state_5.sqlite").write_bytes(b"not sqlite")
        os.environ["SESSION_PEER_CODEX_HOMES"] = json.dumps([str(corrupt)])
        self.assertFalse(self.listing()["ok"])

    def test_utf16_binary_byte_order_does_not_change_global_prefix(self):
        for encoding in ("UTF-16le", "UTF-16be"):
            with self.subTest(encoding=encoding):
                home = self.database(encoding, [(identifier, 5, 0) for identifier in
                                                ("Z", "Ā", "a", "é", "😀", "𐀀", "\ue000")], encoding=encoding)
                self.args.codex_home = str(home)
                self.args.codex_source_limit = None
                expected = self.listing()["sessions"][:4]
                self.args.codex_source_limit = 3
                bounded = self.listing()
                self.assertTrue(bounded["ok"])
                self.assertEqual(bounded["sessions"], expected)

    def test_invalid_archived_metadata_is_checked_only_when_included(self):
        self.database(".codex", [("good", 100, 0), ("", "bad", 1)])
        self.assertTrue(self.listing()["ok"])
        self.args.all = True
        self.assertFalse(self.listing()["ok"])

    def test_each_home_materializes_at_most_limit_plus_sentinel(self):
        homes = [self.database(str(index), [(str(row), row, 0) for row in range(40)]) for index in range(12)]
        os.environ["SESSION_PEER_CODEX_HOMES"] = json.dumps([str(home) for home in homes])
        counts = []
        discover = peer.discover_codex
        def measured(args):
            rows = discover(args)
            counts.append(len(rows))
            return rows
        with mock.patch.object(peer, "discover_codex", side_effect=measured):
            result = self.listing()
        self.assertEqual(counts, [4] * 12)
        self.assertEqual(len(result["sessions"]), 4)
        self.assertTrue(result["discovery"]["codex"]["truncated"])

    def test_explicit_opt_in_cli_validation_and_human_overflow_notice(self):
        self.database(".codex", [(str(i), i, 0) for i in range(6)])
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = peer.main(["list", "--agent", "codex", "--codex-source-limit", "3", "--no-update-notice"])
        self.assertEqual(code, 0)
        self.assertIn("overflow sentinel", output.getvalue())
        for options in (["--agent", "claude"], [], ["--agent", "codex", "--host", "fixture.invalid"],
                        ["--agent", "codex", "--device", "fixture"]):
            with self.subTest(options=options), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertNotEqual(peer.main(["list", *options, "--codex-source-limit", "3", "--json", "--no-update-notice"]), 0)
        for limit in ("0", "-1", "20001"):
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertNotEqual(peer.main(["list", "--agent", "codex", "--codex-source-limit", limit, "--json", "--no-update-notice"]), 0)
