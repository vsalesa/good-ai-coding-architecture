import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".claude/engineering"))
from gcr_exact import lookup
from gcr_index import rebuild
from gcr_retrieval import retrieve


class ExactTests(unittest.TestCase):
    def test_exact_and_ambiguous_routes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            refs = root / ".claude/engineering/references"
            refs.mkdir(parents=True)
            a = refs / "architecture.md"
            b = refs / "testing.md"
            a.write_text("# Architecture rules\nCanonical rules.\n# Shared heading\nFirst.\n", encoding="utf-8")
            b.write_text("# Shared heading\nSecond.\n", encoding="utf-8")
            with sqlite3.connect(":memory:") as db:
                rebuild(db, root, [p.relative_to(root).as_posix() for p in (a, b)])
                calls = []
                def semantic(query, limit):
                    calls.append(query)
                    return []
                def run(query):
                    return retrieve(db, query, sufficient=lambda *_: False, semantic=semantic,
                                    exact=lambda q, n: lookup(db, root, q, n))
                self.assertEqual(run("architecture.md")["source"], "exact")
                self.assertEqual(run("Architecture rules")["source"], "exact")
                self.assertEqual(calls, [])
                self.assertEqual(run("Shared heading")["source"], "hybrid")
                self.assertEqual(run("How do I validate architecture rules?")["source"], "hybrid")
                a.write_text("# Architecture rules\nUpdated.\n", encoding="utf-8")
                self.assertEqual(run("architecture.md")["source"], "hybrid")
                self.assertEqual(len(calls), 3)


if __name__ == "__main__":
    unittest.main()
