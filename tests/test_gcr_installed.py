"""Exercise real installation and GCR CLI without external models."""
import json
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
                self.assertTrue((target / DB).is_file())
                with sqlite3.connect(target / DB) as conn:
                    self.assertGreater(conn.execute("SELECT COUNT(*) FROM gcr_sections").fetchone()[0], 0)
                cli = target / ".claude/engineering/gcr.py"
                args = [cli, "--root", target, "--skills-root", skills]
                payload = json.loads(self.run_cli(*args, "context", "--flow", "audit",
                                                  "--query", "architecture audit", "--budget", "0"))
                self.assertTrue(payload["required"])
                self.assertEqual(payload["optional"], [])
                self.run_cli(*args, "reindex")
                self.assertTrue((target / DB).is_file())


if __name__ == "__main__":
    unittest.main()
