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
        self.plan["mode"] = "greenfield"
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
        state = workflow.load(self.root)
        for row in draft:
            row.update(decision="NOT_APPLICABLE", reason="Fixture scope only", source="fixture",
                       argument={"basis": "OBSERVED_PROJECT" if state["mode"] == "rework" else "REQUIREMENT",
                                 "premise": "The fixture only needs to create a page.",
                                 "analysis": f"{row['candidate']} in {row['group']} is not needed for this fixture.",
                                 "tradeoff": "Introducing new dependencies would require extra testing.",
                                 "conclusion": "Keep the fixture intentionally minimal."})
            if state["mode"] == "rework":
                name = next(p for p, h in state["initial"].items() if p != ".gitignore" and not h.startswith("link:"))
                row["evidence"] = [{"kind": "lines", "path": name, "start_line": 1, "end_line": 1,
                                    "observation": "The fixture provides a preexisting project artifact."}]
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

    def test_existing_option_evidence_is_mandatory_and_verified(self):
        import hashlib
        artifact = self.root / "page.html"
        artifact.write_bytes(b"old page\nlegacy text\n")
        self.cli("init", "--mode", "greenfield", ok=False)
        self.assertEqual(self.cli("init")["mode"], "rework")
        original = self.fill()
        invalid = copy.deepcopy(original)
        invalid[0]["evidence"] = []
        workflow.write(self.root / workflow.DRAFT, invalid)
        self.assertIn("initial project file", self.cli("plan", ok=False)["reason"])
        self.assertTrue(self.cli("status")["remaining"])
        invalid = copy.deepcopy(original)
        invalid[0]["evidence"][0]["path"] = "imaginary.py"
        workflow.write(self.root / workflow.DRAFT, invalid)
        self.assertIn("initial project file", self.cli("plan", ok=False)["reason"])
        invalid = copy.deepcopy(original)
        invalid[0]["evidence"][0].update(end_line=999)
        workflow.write(self.root / workflow.DRAFT, invalid)
        self.assertIn("span", self.cli("plan", ok=False)["reason"])
        invalid = copy.deepcopy(original)
        invalid[0]["evidence"][0].update(kind="file")
        workflow.write(self.root / workflow.DRAFT, invalid)
        self.assertIn("exact line", self.cli("plan", ok=False)["reason"])
        original[0]["evidence"][0]["receipt"] = {"file_sha256": "fabricated"}
        workflow.write(self.root / workflow.DRAFT, original)
        result = self.cli("plan")
        self.assertEqual(result["anchors"], len(original))
        proof = quality.read_json(self.root / workflow.EVIDENCE)["evaluation"][0]["evidence"][0]["receipt"]
        self.assertEqual(proof["file_sha256"], hashlib.sha256(artifact.read_bytes()).hexdigest())
        self.assertEqual(proof["span_sha256"], hashlib.sha256(b"old page\n").hexdigest())
        workflow.write(self.root / workflow.PLAN, self.plan)
        self.assertIn("mode", self.cli("seal", ok=False)["reason"])
        self.plan["mode"] = "rework"
        workflow.write(self.root / workflow.PLAN, self.plan)
        decision = self.cli("seal")["human_decision_fields"]
        decision["approved_by"] = "fixture human"
        self.approve(decision)
        self.cli("start", "C1")
        artifact.write_text("ok")
        self.assertEqual(self.cli("verify", "C1")["phase"], "READY")
        # Old evidence stays historically valid after an approved change.
        self.assertIsNone(quality.approval_problem(self.root, self.policy, decision))

    def test_greenfield_requires_argument_not_faked_project_evidence(self):
        self.assertEqual(self.cli("init")["mode"], "greenfield")
        original = self.fill()
        invalid = copy.deepcopy(original)
        invalid[0]["argument"]["analysis"] = "TBD"
        workflow.write(self.root / workflow.DRAFT, invalid)
        self.assertIn("argument.analysis", self.cli("plan", ok=False)["reason"])
        invalid = copy.deepcopy(original)
        invalid[1]["argument"] = invalid[0]["argument"]
        workflow.write(self.root / workflow.DRAFT, invalid)
        self.assertIn("Copied argument", self.cli("plan", ok=False)["reason"])
        invalid = copy.deepcopy(original)
        invalid[0]["argument"]["basis"] = "OBSERVED_PROJECT"
        workflow.write(self.root / workflow.DRAFT, invalid)
        self.assertIn("argument basis", self.cli("plan", ok=False)["reason"])
        self.assertEqual(self.cli("init", "--restart", "--mode", "greenfield")["mode"], "greenfield")
        self.fill()
        self.assertEqual(self.cli("plan")["phase"], "PLANNING")

    def test_file_anchors_reject_escape_and_symlink(self):
        target = self.root / "real.txt"
        target.write_text("actual file")
        (self.root / "alias.txt").symlink_to(target)
        self.cli("init")
        original = self.fill()
        for path in ("../outside.txt", "/etc/passwd", "alias.txt", ".gitignore"):
            invalid = copy.deepcopy(original)
            invalid[0]["evidence"][0]["path"] = path
            workflow.write(self.root / workflow.DRAFT, invalid)
            self.cli("plan", ok=False)

    def test_binary_receipt_and_source_changed_before_seal(self):
        image = self.root / "artifact.bin"
        image.write_bytes(b"\x00\xffdocument")
        self.cli("init")
        rows = self.fill()
        for row in rows:
            row["evidence"][0] = {"kind": "file", "path": "artifact.bin",
                                   "observation": "The original fixture is a binary artifact; content not interpreted."}
        workflow.write(self.root / workflow.DRAFT, rows)
        self.cli("plan")
        evidence = quality.read_json(self.root / workflow.EVIDENCE)["evaluation"][0]["evidence"][0]
        self.assertIn(evidence["receipt"]["limitation"], {"BINARY", "NON_UTF8"})
        image.write_bytes(b"modified")
        self.assertIn("Files changed", self.cli("seal", ok=False)["reason"])

    def test_brief_only_explicit_greenfield(self):
        (self.root / "README.md").write_text("The proposed app is not implemented.")
        self.assertEqual(self.cli("init", "--mode", "greenfield")["mode"], "greenfield")
        self.fill()
        self.cli("plan")


if __name__ == "__main__":
    unittest.main()
