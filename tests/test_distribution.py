"""Regression checks for the public entry points; no hosted model required."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

KIT = Path(__file__).resolve().parents[1]

class DistributionTests(unittest.TestCase):
    def test_manifests_and_package_agree(self):
        manifest = json.loads((KIT / ".claude-plugin/plugin.json").read_text())
        marketplace = json.loads((KIT / ".claude-plugin/marketplace.json").read_text())
        package = json.loads((KIT / "package.json").read_text())
        self.assertEqual(manifest["name"], marketplace["plugins"][0]["name"])
        self.assertEqual(manifest["version"], package["version"])
        self.assertEqual((KIT / marketplace["plugins"][0]["source"]).resolve(), KIT)
        skills = KIT / manifest["skills"]
        self.assertEqual(skills.resolve(), (KIT / ".claude/skills").resolve())
        routes = json.loads((KIT / ".claude/engineering/routes.json").read_text())
        self.assertTrue(set(routes["triggers"]) <= {p.parent.name for p in skills.glob("*/SKILL.md")})
        self.assertTrue((KIT / "skills/gaica-setup/SKILL.md").is_file())
        self.assertTrue((KIT / package["bin"]["gaica"]).is_file())
        self.assertFalse("hooks" in manifest)  # hooks remain opt-in in each target
        self.assertTrue(package["private"])  # no accidental registry publication

    def test_readme_relative_links(self):
        readme = (KIT / "README.md").read_text()
        for link in re.findall(r"\]\(([^)]+)\)", readme):
            if not (link.startswith(("https://", "http://", "#"))):
                self.assertTrue((KIT / link.split("#", 1)[0]).exists(), link)

    def test_disposable_demo(self):
        result = subprocess.run([sys.executable, str(KIT / "tools/demo_quality_gate.py")],
                                capture_output=True, text=True, check=True)
        for expected in ["Gate: BLOCKED", "Callback pre_tool: deny", "Gate: FAIL",
                         "New session restored the unresolved violation.", "Gate: PASS",
                         "Disposable fixture removed."]:
            self.assertIn(expected, result.stdout)

    @unittest.skipUnless(shutil.which("node"), "Node unavailable; Python installer still supported")
    def test_node_wrapper_installs_without_global_changes(self):
        package = json.loads((KIT / "package.json").read_text())
        cli = KIT / package["bin"]["gaica"]
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "fixture"
            cmd = ["node", str(cli), "install", "--target", str(target), "--harness", "codex"]
            subprocess.run([*cmd, "--dry-run"], capture_output=True, text=True, check=True)
            self.assertFalse(target.exists())
            subprocess.run([*cmd, "--enable-hooks", "--github-ci"], capture_output=True,
                           text=True, check=True)
            self.assertTrue((target / ".codex/hooks.json").is_file())
            self.assertTrue((target / ".github/workflows/architecture-gate.yml").is_file())
            self.assertTrue((target / ".claude/engineering/quality.py").is_file())

if __name__ == "__main__":
    unittest.main()
