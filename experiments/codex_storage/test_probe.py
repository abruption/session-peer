import os
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest import mock

from probe import MetadataClient, ProbeError, opened_store, private_root, sample


class StorageObservation(unittest.TestCase):
    @unittest.skipUnless(Path("/proc/self/fd").is_dir(), "Linux procfs required")
    def test_open_store_is_deduplicated_and_refuses_outside_or_ambiguous_candidates(self):
        with tempfile.TemporaryDirectory(prefix="codex-storage-observation-") as directory:
            root = Path(directory)
            left, right = root / "a", root / "b"
            left.mkdir()
            right.mkdir()
            pid = os.getpid()
            with closing(sqlite3.connect(left / "state_5.sqlite")) as first:
                first.execute("CREATE TABLE own_fixture (id INTEGER)")
                with (left / "state_5.sqlite").open("rb"):
                    self.assertEqual(opened_store(pid, {left: "A"}), "A")
                    with self.assertRaisesRegex(ProbeError, "outside_fixture"):
                        opened_store(pid, {})
                    with closing(sqlite3.connect(right / "state_5.sqlite")):
                        with self.assertRaisesRegex(ProbeError, "absent_or_ambiguous"):
                            opened_store(pid, {left: "A", right: "B"})

    def test_readback_does_not_select_the_database_observation(self):
        left, right = Path("/fixture/a"), Path("/fixture/b")
        client = mock.Mock()
        client.call.return_value = {"config": {"sqlite_home": str(right)}}
        with mock.patch("probe.opened_store", return_value="A"):
            self.assertEqual(sample(42, client, {left: "A", right: "B"}),
                             {"openDatabase": "A", "configRead": "B"})

    @unittest.skipUnless(os.name == "posix", "POSIX scratch permissions")
    def test_scratch_rejects_public_permissions_and_project_ancestors(self):
        with tempfile.TemporaryDirectory(prefix="codex-storage-root-") as directory:
            root = Path(directory).resolve()
            child = root / "child"
            child.mkdir(mode=0o700)
            self.assertEqual(private_root(child), child)
            child.chmod(0o755)
            with self.assertRaisesRegex(ProbeError, "private_scratch_required"):
                private_root(child)
            child.chmod(0o700)
            (root / ".codex").mkdir()
            with self.assertRaisesRegex(ProbeError, "scratch_has_project_configuration"):
                private_root(child)

    def test_metadata_reply_must_arrive_within_deadline(self):
        client = MetadataClient(mock.Mock(), mock.Mock(), deadline=0)
        with self.assertRaisesRegex(ProbeError, "metadata_deadline"):
            client.call("config/read", {})
        client.reader.select.assert_not_called()


if __name__ == "__main__":
    unittest.main()
