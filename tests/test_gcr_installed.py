"""Exercise real installation and GCR CLI without external models."""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
DB = Path(".hms-state/gcr/index.sqlite")


class GCRInstalledTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.check_output([sys.executable, *map(str, args)], text=True)

    def test_installed_profiles(self):
        for profile, skills in (("claude", ".claude/skills"), ("codex", ".agents/skills"),
                                ("opencode", ".opencode/skills")):
            with self.subTest(profile=profile), tempfile.TemporaryDirectory() as directory:
                target = Path(directory)
                self.run_cli(ROOT / "install.py", "--target", target, "--harness", profile, "--dry-run")
                self.assertEqual(list(target.iterdir()), [])
                self.run_cli(ROOT / "install.py", "--target", target, "--harness", profile)
                instructions = target / ("CLAUDE.md" if profile == "claude" else "AGENTS.md")
                body = instructions.read_text(encoding="utf-8")
                self.assertIn(f'gcr.py --root . --skills-root "{skills}/" context', body)
                self.assertIn("mandatory skills", body)
                self.assertTrue((target / DB).is_file())
                with sqlite3.connect(target / DB) as conn:
                    self.assertGreater(conn.execute("SELECT COUNT(*) FROM gcr_sections").fetchone()[0], 0)
                cli = target / ".claude/engineering/gcr.py"
                args = [cli, "--root", target, "--skills-root", skills]
                self.assertEqual(json.loads(self.run_cli(*args, "stats"))["status"], "not_observed")
                payload = json.loads(self.run_cli(*args, "context", "--flow", "audit",
                                                  "--query", "architecture audit", "--budget", "0"))
                self.assertTrue(payload["required"])
                self.assertEqual(payload["optional"], [])
                self.assertEqual(payload["observation"]["status"], "recorded")
                stats = json.loads(self.run_cli(*args, "stats"))
                self.assertEqual(stats["recorded_context_calls"], 1)
                self.assertEqual(stats["selected"], 0)
                self.assertNotIn("architecture audit", json.dumps(stats))
                self.run_cli(*args, "reindex")
                self.assertTrue((target / DB).is_file())
                self.assertEqual(json.loads(self.run_cli(*args, "stats"))["recorded_context_calls"], 1)

    def test_opt_in_qmd_missing_is_lexical_fallback(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            # Absolute Python interpreter works with PATH empty; no real QMD
            # binary or external model download can be triggered by this test.
            env = dict(os.environ, PATH=str(target / "no-executables"))
            output = subprocess.check_output(
                [sys.executable, str(ROOT / "install.py"), "--target", str(target),
                 "--enable-qmd"], env=env, text=True)
            self.assertIn('"qmd_status": "unavailable"', output)
            self.assertTrue((target / DB).is_file())
            self.assertTrue((target / ".hms-state/gcr/qmd/enabled").is_file())
            cli = target / ".claude/engineering/gcr.py"
            payload = json.loads(subprocess.check_output(
                [sys.executable, str(cli), "--root", str(target), "context",
                 "--flow", "audit", "--query", "How do I audit an architecture?",
                 "--budget", "0"], env=env, text=True))
            self.assertEqual(payload["retrieval_status"], "semantic_unavailable")
            self.assertEqual(payload["retrieval_source"], "fts5-bm25")
            self.assertTrue(payload["required"])
            stats = json.loads(self.run_cli(cli, "--root", target, "stats"))
            self.assertEqual(stats["retrieval_statuses"], {"semantic_unavailable": 1})


if __name__ == "__main__":
    unittest.main()
