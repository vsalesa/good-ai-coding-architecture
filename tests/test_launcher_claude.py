import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "cli"))
import launch_claude as launcher


class LauncherTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "gaica"
        self.root.mkdir()
        for path in ("CLAUDE.md", ".claude/settings.json",
                     ".claude/engineering/hooks.py", ".claude/engineering/gcr.py",
                     ".claude/engineering/routes.json", ".claude/engineering/workflow.py",
                     ".claude/engineering/policy.json",
                     ".claude/skills/good-ai-coding-architecture/SKILL.md"):
            file = self.root / path
            file.parent.mkdir(parents=True, exist_ok=True)
            file.touch()
        (self.root / "CLAUDE.md").write_text(launcher.MARKER, encoding="utf-8")
        self.settings = self.root / ".claude/settings.json"
        self.settings.write_text(json.dumps({"hooks": {k: [v] for k, v in launcher.hook_groups("claude").items()}}), encoding="utf-8")
        self.addCleanup(patch.stopall)
        patch.dict(os.environ, {"CLAUDE_CODE_SIMPLE": "", "CLAUDE_CODE_SAFE_MODE": ""}).start()
        patch.object(launcher.Path, "cwd", return_value=self.root).start()
        patch.object(launcher.shutil, "which", side_effect=lambda name: "/bin/" + name).start()

    def test_check_does_not_launch(self):
        with patch.object(launcher.os, "execv") as launch, patch.object(launcher.subprocess, "call") as call:
            self.assertEqual(launcher.main(["--check"]), 0)
            launch.assert_not_called()
            call.assert_not_called()

    def test_missing_hooks_blocks_launch(self):
        self.settings.write_text("{}", encoding="utf-8")
        self.assertEqual(launcher.main(["--check"]), 1)

    def test_local_disable_blocks_launch(self):
        (self.root / ".claude/settings.local.json").write_text('{"disableAllHooks": true}', encoding="utf-8")
        self.assertEqual(launcher.main(["--check"]), 1)

    def test_missing_runtime_blocks_launch(self):
        (self.root / ".claude/engineering/gcr.py").unlink()
        self.assertEqual(launcher.main(["--check"]), 1)

    def test_new_install_instructions_and_legacy_preservation(self):
        from install import append_instructions
        fresh = self.root / "fresh.md"
        text = append_instructions(fresh, ".claude/skills")
        self.assertIn("Installed project root", text)
        self.assertIn("gaica-setup skill is an alternative", text)
        self.assertIn("greenfield", text)
        legacy = self.root / "CLAUDE.md"
        self.assertEqual(append_instructions(legacy, ".claude/skills"), legacy.read_text(encoding="utf-8"))

    def test_missing_workflow_blocks_launch(self):
        (self.root / ".claude/engineering/workflow.py").unlink()
        self.assertEqual(launcher.main(["--check"]), 1)

    def test_bare_environment_blocks_launch(self):
        with patch.dict(os.environ, {"CLAUDE_CODE_SIMPLE": "1"}):
            self.assertEqual(launcher.main(["--check"]), 1)

    def test_posix_launch_appends_root_context_without_modifying_project(self):
        original = (self.root / "CLAUDE.md").read_bytes()
        with patch.object(launcher.os, "name", "posix"), patch.object(launcher.os, "execv", return_value=0) as execute:
            self.assertEqual(launcher.main([]), 0)
            execute.assert_called_once_with("/bin/claude", ["/bin/claude", "--append-system-prompt", launcher.BOOTSTRAP_CONTEXT])
        self.assertEqual((self.root / "CLAUDE.md").read_bytes(), original)
        self.assertIn("project root", launcher.BOOTSTRAP_CONTEXT)
        self.assertIn("gaica-setup", launcher.BOOTSTRAP_CONTEXT)
        self.assertIn("approval", launcher.BOOTSTRAP_CONTEXT)

    def test_windows_exit_status(self):
        with patch.object(launcher.os, "name", "nt"), patch.object(launcher.subprocess, "call", return_value=7) as execute:
            # Avoid pathlib switching platform classes inside this Linux-hosted unit test.
            with patch.object(launcher, "validate_project"):
                self.assertEqual(launcher.main([]), 7)
                execute.assert_called_once_with(["/bin/claude", "--append-system-prompt", launcher.BOOTSTRAP_CONTEXT])


if __name__ == "__main__":
    unittest.main()


