"""Strict workflow regression: missing options, ordering, approval, scope, receipts."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT / ".claude/engineering"))
import quality
import workflow
import workflow_catalog


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        subprocess.run([sys.executable, str(KIT / "install.py"), "--target", str(self.root)],
                       check=True, capture_output=True)
        self.core = self.root / quality.CONFIG
        self.policy = quality.read_json(self.core / "policy.json")
        self.policy["commands"] = [{"id": "test", "argv": [sys.executable, "-c",
             "from pathlib import Path; assert Path('page.html').read_text() == 'ok'"]}]
        self.policy["operations"] = [{"id": "generate", "argv": [sys.executable, "-c",
             "from pathlib import Path; Path('result.txt').write_text('generated')"]}]
        workflow.write(self.core / "policy.json", self.policy)
        self.plan = json.loads((KIT / "examples/preimplementation-plan.json").read_text())
        self.plan["changes"][0].update(paths=["page.html"], check_ids=["test"])
        self.plan["changes"][1].update(paths=["result.txt"], check_ids=["test"], operation_ids=["generate"])

    def cli(self, *args, ok=True):
        p = subprocess.run([sys.executable, str(self.core / "workflow.py"), "--root", str(self.root), *args],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0 if ok else 2, p.stdout + p.stderr)
        return json.loads(p.stdout if ok else p.stderr)

    def hook(self, event, **kwargs):
        return subprocess.run([sys.executable, str(self.core / "hooks.py")],
            input=json.dumps({"hook_event_name": event, "session_id": "strict-fixture", **kwargs}),
            capture_output=True, text=True, env={**os.environ, "GAICA_PROJECT_DIR": str(self.root)})

    def fill(self):
        draft = quality.read_json(self.root / workflow.DRAFT)
        for row in draft:
            row.update(decision="NOT_APPLICABLE", reason="Fixture scope only", source="fixture")
        workflow.write(self.root / workflow.DRAFT, draft)
        return draft

    def seal(self):
        self.cli("init", "--profile", "Python")
        self.fill()
        self.cli("plan")
        workflow.write(self.root / workflow.PLAN, self.plan)
        result = self.cli("seal")
        decision = result["human_decision_fields"]
        decision["approved_by"] = "fixture human"
        return decision

    def approve(self, decision):
        workflow.write(self.core / "decision.json", decision)

    def test_candidate_coverage_detects_agents_and_missing_duplicate(self):
        (self.root / "pyproject.toml").write_text("[project]\ndependencies=['langgraph']")
        data = self.cli("init")
        self.assertIn(workflow_catalog.AGENT, data["profiles"])
        queue = quality.read_json(self.root / workflow.DRAFT)
        groups = {r["group"] for r in queue if r["group"].startswith("agent/")}
        self.assertEqual(len(groups), 16)
        self.assertGreater(len(queue), 140)
        original = self.fill()
        workflow.write(self.root / workflow.DRAFT, original[:-1])
        self.assertIn("Missing", self.cli("plan", ok=False)["reason"])
        workflow.write(self.root / workflow.DRAFT, original + [original[0]])
        self.assertIn("duplicate", self.cli("plan", ok=False)["reason"])
        workflow.write(self.root / workflow.DRAFT, original)
        self.assertEqual(self.cli("plan")["phase"], "PLANNING")
        self.assertEqual(self.hook("PreToolUse", tool_name="Write",
                         tool_input={"file_path": workflow.DRAFT.as_posix()}).returncode, 2)

    def test_end_to_end_and_changed_files(self):
        decision = self.seal()
        self.cli("start", "C1", ok=False)
        self.approve(decision)
        self.cli("start", "C2", ok=False)
        self.cli("start", "C1")
        self.assertEqual(self.hook("PreToolUse", tool_name="Write",
                         tool_input={"file_path": "other.txt", "content": "no"}).returncode, 2)
        self.assertEqual(self.hook("PreToolUse", tool_name="Write",
                         tool_input={"file_path": "page.html", "content": "ok"}).returncode, 0)
        self.cli("verify", "C1", ok=False)
        (self.root / "page.html").write_text("ok")
        (self.root / "out.txt").write_text("scope bypass")
        self.assertIn("Out-of-scope", self.cli("verify", "C1", ok=False)["reason"])
        (self.root / "out.txt").unlink()
        self.assertEqual(self.cli("verify", "C1")["phase"], "READY")
        self.assertEqual(quality.assess(self.root)["status"], "BLOCKED")
        self.cli("start", "C2")
        self.cli("verify", "C2", ok=False)
        self.cli("apply", "C2")
        self.assertEqual((self.root / "result.txt").read_text(), "generated")
        self.cli("verify", "C2")
        self.assertEqual(self.cli("finish")["phase"], "COMPLETE")
        self.assertEqual(quality.assess(self.root)["status"], "PASS")
        (self.root / "result.txt").write_text("changed")
        self.assertEqual(quality.assess(self.root)["status"], "BLOCKED")

    def test_approval_report_policy_and_restart(self):
        decision = self.seal()
        self.approve(decision)
        self.assertIsNone(quality.approval_problem(self.root, self.policy, decision))
        altered = copy.deepcopy(decision)
        altered["architecture"] = "different"
        self.assertIsNotNone(quality.approval_problem(self.root, self.policy, altered))
        report = self.root / decision["report_path"]
        original = report.read_bytes()
        report.write_bytes(original + b"\nchanged")
        self.cli("start", "C1", ok=False)
        report.write_bytes(original)
        self.cli("init", ok=False)
        self.cli("init", "--restart")
        self.cli("start", "C1", ok=False)
        self.assertEqual(self.hook("TaskCompleted").returncode, 2)

    def test_preapproval_and_missing_checks(self):
        self.cli("init")
        self.fill()
        self.cli("seal", ok=False)
        (self.root / "premature.md").write_text("unapproved")
        self.cli("plan", ok=False)
        (self.root / "premature.md").unlink()
        self.cli("plan")
        self.plan["changes"][0]["check_ids"] = []
        workflow.write(self.root / workflow.PLAN, self.plan)
        self.assertIn("executable check", self.cli("seal", ok=False)["reason"])


if __name__ == "__main__":
    unittest.main()
