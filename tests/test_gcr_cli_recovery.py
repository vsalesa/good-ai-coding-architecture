"""CLI freshness and mandatory skills survive an unavailable optional index."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).resolve().parents[1] / ".claude/engineering/gcr.py"


class RecoveryTests(unittest.TestCase):
    def test_create_refresh_and_corrupt_index(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            engineering = root / ".claude/engineering"
            refs = engineering / "references"
            refs.mkdir(parents=True)
            (engineering / "routes.json").write_text(json.dumps({
                "schema_version": 1, "flows": {"audit": ["mandatory"]},
                "always_for_code": [], "domain_flows": {}, "triggers": {}
            }), encoding="utf-8")
            skill = root / ".claude/skills/mandatory"
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text("Mandatory instructions.", encoding="utf-8")
            ref = refs / "example.md"
            ref.write_text("# Old heading\noldcanonical\n", encoding="utf-8")
            def context():
                return json.loads(subprocess.check_output(
                    [sys.executable, str(CLI), "--root", str(root), "context",
                     "--flow", "audit", "--query", "example.md"], text=True))
            self.assertEqual(context()["index_status"], "rebuilt")
            self.assertEqual(context()["index_status"], "fresh")
            ref.write_text("# New heading\nnewcanonical\n", encoding="utf-8")
            result = context()
            self.assertEqual(result["index_status"], "rebuilt")
            self.assertIn("newcanonical", result["optional"][0]["body"])
            database = root / ".hms-state/gcr/index.sqlite"
            database.write_bytes(b"not sqlite")
            result = context()
            self.assertEqual(result["retrieval_status"], "index_unavailable")
            self.assertEqual(result["optional"], [])
            self.assertEqual(result["required"][0]["content"], "Mandatory instructions.")
            self.assertEqual(database.read_bytes(), b"not sqlite")


if __name__ == "__main__":
    unittest.main()
