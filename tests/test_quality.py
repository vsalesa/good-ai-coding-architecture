"""Portable acceptance tests. No third-party packages required."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[1] / ".claude/engineering/quality.py"

class QualityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.config = self.root / ".claude/engineering"
        self.config.mkdir(parents=True)
        self.write("policy.json", {"exclude": [], "commands": [], "review": {"file_lines": 300}, "max_rework": 3})
        self.write("decision.json", {"status": "approved", "mode": "rework", "architecture": "layered", "scaffold": "retain", "approved_by": "test fixture"})

    def write(self, name, data):
        (self.config / name).write_text(json.dumps(data), encoding="utf-8")

    def run_gate(self, action):
        result = subprocess.run([sys.executable, str(ENGINE), "--root", str(self.root), action], capture_output=True, text=True)
        return result, json.loads(result.stdout)

    def test_inline_rejected_then_fixed(self):
        f = self.root / "index.html"
        f.write_text('<style>p{color:red}</style><button onclick="a()" style="color:red">Save</button><script>doIt()</script>')
        r, report = self.run_gate("check")
        self.assertNotEqual(r.returncode, 0)
        self.assertGreaterEqual(len(report["blocking"]), 4)
        f.write_text('<link rel="stylesheet" href="app.css"><button class="save">Save</button><script src="app.js"></script>')
        r, report = self.run_gate("check")
        self.assertEqual(r.returncode, 0)
        self.assertEqual(report["status"], "PASS")

    def test_approval_required(self):
        self.write("decision.json", {"status":"pending"})
        r, report = self.run_gate("check")
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(report["status"], "BLOCKED")

    def test_baseline_does_not_hide_new_duplicate(self):
        f = self.root / "index.html"
        f.write_text('<button style="color:red">A</button>')
        r, report = self.run_gate("audit")
        self.write("baseline.json", report["counts"])
        r, report = self.run_gate("check")
        self.assertEqual(r.returncode, 0)
        f.write_text('<button style="color:red">A</button><button style="color:red">B</button>')
        r, report = self.run_gate("check")
        self.assertNotEqual(r.returncode, 0)

    def test_validator_failure_is_not_pass(self):
        self.write("policy.json", {"exclude": [], "commands": [{"id":"missing","argv":["not-a-real-executable-123456"]}]})
        r, report = self.run_gate("check")
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(report["status"], "VALIDATOR_ERROR")

    def test_literal_ui_text(self):
        self.write("policy.json", {"exclude": [], "commands": [], "html_ui_literals": True})
        f = self.root / "page.html"
        f.write_text('<button>Save</button><input placeholder="Search">')
        r, report = self.run_gate("check")
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual([v["rule"] for v in report["blocking"]].count("WEB-LITERAL-UI"), 2)
        f.write_text('<button>{{ save_label }}</button><input placeholder="{{ search_label }}">')
        r, report = self.run_gate("check")
        self.assertEqual(r.returncode, 0)
    def test_python_syntax(self):
        (self.root / "broken.py").write_text("def broken(:\n")
        r, report = self.run_gate("check")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("PY-SYNTAX", [v["rule"] for v in report["blocking"]])

if __name__ == "__main__":
    unittest.main()
