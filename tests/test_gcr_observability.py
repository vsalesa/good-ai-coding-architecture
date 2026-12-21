"""GCR usage receipts keep counts only: omission reasons without queries or content."""
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".claude/engineering"))
import gcr_observability as obs  # noqa: E402


def result(*reasons):
    return {"retrieval_source": "fts5-bm25", "retrieval_status": "insufficient", "index_status": "ready",
            "required": ["a"] * 3, "ledger": [{"path": f"p{i}.md", "heading": "SECRET heading", "reason": r}
                                              for i, r in enumerate(reasons)]}


class GCRObservabilityTests(unittest.TestCase):
    def test_omission_reasons_are_counted_without_content(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            receipt = obs.record(root, result("included", "optional_budget", "optional_budget", "duplicate"), 7)
            self.assertEqual(receipt["omission_reasons"], {"duplicate": 1, "optional_budget": 2})
            obs.record(root, result("included_partial", "stale_index"), 5)
            stats = obs.stats(root)
            self.assertEqual(stats["omission_reasons"], {"duplicate": 1, "optional_budget": 2, "stale_index": 1})
            self.assertEqual(stats["latest"]["omission_reasons"], {"stale_index": 1})
            self.assertNotIn("SECRET", json.dumps(stats))

    def test_existing_usage_database_is_migrated(self):
        # GAICA-001 stores predate the reasons column and must keep working.
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / obs.RELATIVE
            path.parent.mkdir(parents=True)
            with sqlite3.connect(path) as db:
                db.execute("""CREATE TABLE usage (id INTEGER PRIMARY KEY, timestamp TEXT NOT NULL, engine TEXT NOT NULL,
                    retrieval_status TEXT NOT NULL, index_status TEXT NOT NULL, required INTEGER NOT NULL,
                    selected INTEGER NOT NULL, omitted INTEGER NOT NULL, elapsed_ms INTEGER NOT NULL)""")
                db.execute("INSERT INTO usage VALUES (1,'2026-12-18T06:40:40+00:00','fts5-bm25','insufficient','ready',11,6,4,11)")
            before = obs.stats(root)
            self.assertEqual(before["recorded_context_calls"], 1)
            self.assertEqual(before["omission_reasons"], {})
            obs.record(root, result("optional_budget"), 3)
            after = obs.stats(root)
            self.assertEqual(after["recorded_context_calls"], 2)
            self.assertEqual(after["omission_reasons"], {"optional_budget": 1})


if __name__ == "__main__":
    unittest.main()
