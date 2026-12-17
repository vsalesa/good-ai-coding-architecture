"""Freshness checks must notice changes, deletes, adds and legacy schemas."""
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".claude/engineering"))
import gcr_index


class FreshnessTests(unittest.TestCase):
    def test_change_add_delete_rebuild_and_legacy_index(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            refs = root / ".claude/engineering/references"
            refs.mkdir(parents=True)
            a = refs / "a.md"
            a.write_text("# Old heading\noldtoken\n", encoding="utf-8")
            with sqlite3.connect(":memory:") as db:
                # A legacy table has no corpus/version manifest.
                db.execute("CREATE VIRTUAL TABLE gcr_sections USING fts5(path, heading, body, digest UNINDEXED)")
                self.assertEqual(gcr_index.ensure_index(db, root), "rebuilt")
                self.assertEqual(gcr_index.ensure_index(db, root), "fresh")
                self.assertTrue(gcr_index.search(db, "oldtoken"))
                a.write_text("# New heading\nnewtoken\n", encoding="utf-8")
                self.assertEqual(gcr_index.ensure_index(db, root), "rebuilt")
                self.assertFalse(gcr_index.search(db, "oldtoken"))
                self.assertTrue(gcr_index.search(db, "newtoken"))
                b = refs / "b.md"
                b.write_text("# Another heading\nothertoken\n", encoding="utf-8")
                self.assertEqual(gcr_index.ensure_index(db, root), "rebuilt")
                self.assertTrue(gcr_index.search(db, "othertoken"))
                a.unlink()
                self.assertEqual(gcr_index.ensure_index(db, root), "rebuilt")
                self.assertFalse(gcr_index.search(db, "newtoken"))
                self.assertEqual(gcr_index.ensure_index(db, root), "fresh")


if __name__ == "__main__":
    unittest.main()
