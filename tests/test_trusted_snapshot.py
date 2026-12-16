"""Verify closed-world capture of operator-prepared artifact files."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ENGINE = Path(__file__).resolve().parents[1] / ".claude" / "engineering"
sys.path.insert(0, str(ENGINE))
from trusted_snapshot import capture, verify_snapshot, portable_name
from workflow_catalog import digest


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve() / "artifact"
        self.root.mkdir()
        (self.root / "src").mkdir()
        self.file = self.root / "src" / "app.py"
        self.file.write_bytes(b"print('reviewed')\n")

    def test_exact_capture_and_digest(self):
        expected = {"src/app.py": str(self.file.stat().st_mode & 0o111) + ":" +
                    hashlib.sha256(self.file.read_bytes()).hexdigest()}
        self.assertEqual(capture(self.root), expected)
        self.assertEqual(verify_snapshot(self.root, digest(expected)), expected)

    def test_changed_missing_and_extra_file(self):
        original = self.file.read_bytes()
        expected = digest(capture(self.root))
        self.file.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "differs"):
            verify_snapshot(self.root, expected)
        self.file.write_bytes(original)
        (self.root / ".gitignore").write_text("*\n", encoding="utf-8")
        (self.root / "hidden").write_bytes(b"unexpected")
        self.assertIn("hidden", capture(self.root))
        with self.assertRaisesRegex(ValueError, "differs"):
            verify_snapshot(self.root, expected)
        (self.root / ".gitignore").unlink()
        (self.root / "hidden").unlink()
        self.file.unlink()
        (self.root / "replacement").write_bytes(original)
        with self.assertRaisesRegex(ValueError, "differs"):
            verify_snapshot(self.root, expected)

    def test_symlink_rejected(self):
        link = self.root / "linked"
        try:
            link.symlink_to(self.file)
        except (OSError, NotImplementedError):
            self.skipTest("Symlink creation unavailable")
        with self.assertRaisesRegex(ValueError, "Linked"):
            capture(self.root)

    def test_hardlink_rejected(self):
        try:
            os.link(self.file, self.root / "alias")
        except (OSError, NotImplementedError):
            self.skipTest("Hard links unavailable")
        with self.assertRaisesRegex(ValueError, "Hard-linked"):
            capture(self.root)

    def test_nonportable_names(self):
        for name in ("CON", "a:b", "name.", "bad\\name", "trailing ", "NUL.txt"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                portable_name(name)
        self.assertEqual(portable_name("Example"), portable_name("example"))

    def test_limits(self):
        with patch("trusted_snapshot.MAX_BYTES", 1), self.assertRaisesRegex(ValueError, "byte limit"):
            capture(self.root)
        with patch("trusted_snapshot.MAX_ENTRIES", 1), self.assertRaisesRegex(ValueError, "entry limit"):
            capture(self.root)
        with patch("trusted_snapshot.MAX_DEPTH", 0), self.assertRaisesRegex(ValueError, "depth limit"):
            capture(self.root)

    def test_case_alias_collision(self):
        first, second = self.root / "Case", self.root / "case"
        first.touch()
        if second.exists():
            self.skipTest("Case-insensitive filesystem")
        second.touch()
        with self.assertRaisesRegex(ValueError, "Ambiguous"):
            capture(self.root)

    def test_cli(self):
        command = [sys.executable, str(ENGINE / "trusted_snapshot.py"), "--root", str(self.root)]
        result = subprocess.run(command, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), capture(self.root))
        result = subprocess.run(command + ["--expected-sha256", "0"*64],
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stderr)["status"], "blocked")


if __name__ == "__main__":
    unittest.main()
