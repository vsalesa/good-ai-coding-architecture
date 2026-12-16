"""Regression tests for configuration, measured inventory and visual approval."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT / ".claude/engineering"))
import configure
import plan_report
import quality
import scorecard


class PreimplementationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        subprocess.run([sys.executable, str(KIT / "install.py"), "--target", str(self.root)],
                       check=True, capture_output=True)
        self.core = self.root / quality.CONFIG
        self.plan = json.loads((KIT / "examples/preimplementation-plan.json").read_text())
        self.page = self.root / "page.html"
        self.page.write_text('<button style="color:red" onclick="save()">Save</button>')

    def test_inventory_and_comparison(self):
        before = scorecard.capture(self.root)
        self.assertEqual(before["metrics"]["raw_blocking_findings"], 3)
        self.page.write_text('<button>{{ label }}</button>')
        after = scorecard.capture(self.root)
        delta = scorecard.compare(before, after)
        self.assertEqual(delta["metrics"]["raw_blocking_findings"]["delta"], -3)
        self.assertEqual(delta["acceptance"], "NOT_EVALUATED")
        self.assertEqual(delta["new_raw_findings"], 0)

    def test_new_violation_even_when_count_falls(self):
        before = scorecard.capture(self.root)
        self.page.write_text('<style>button {color:red}</style>')
        result = scorecard.compare(before, scorecard.capture(self.root))
        self.assertEqual(result["new_raw_findings"], 1)
        self.assertLess(result["metrics"]["raw_blocking_findings"]["delta"], 0)

    def test_changed_scope_and_changed_baseline(self):
        before = scorecard.capture(self.root)
        (self.core / "baseline.json").write_text(json.dumps({before["findings"][0]["fingerprint"]: 1}))
        delta = scorecard.compare(before, scorecard.capture(self.root))
        self.assertTrue(delta["baseline_changed"])
        self.assertNotIn("effective_blocking_findings", delta["metrics"])
        policy = json.loads((self.core / "policy.json").read_text())
        policy["html_ui_literals"] = False
        (self.core / "policy.json").write_text(json.dumps(policy))
        delta = scorecard.compare(before, scorecard.capture(self.root))
        self.assertEqual(delta["status"], "NOT_COMPARABLE")
        self.assertNotIn("metrics", delta)

    def test_report_and_approval_digest(self):
        before = scorecard.capture(self.root)
        report = self.root / "report.md"
        report.write_text(plan_report.render(self.plan, before), encoding="utf-8")
        self.assertIn("flowchart LR", report.read_text())
        self.assertIn("Skill discovery", report.read_text())
        self.assertIn("Planned changes by execution method", report.read_text())
        decision = {"status":"approved","architecture":"modular","scaffold":"retain","approved_by":"fixture"}
        policy = json.loads((self.core / "policy.json").read_text())
        policy["require_workflow"] = False  # isolate legacy report digest behavior
        (self.core / "policy.json").write_text(json.dumps(policy))
        self.assertIsNotNone(quality.approval_problem(self.root, policy, decision))
        decision.update(report_path=report.name, report_sha256=hashlib.sha256(report.read_bytes()).hexdigest())
        (self.core / "decision.json").write_text(json.dumps(decision))
        self.assertIsNone(quality.approval_problem(self.root, policy, decision))
        self.page.write_text('<button>{{ label }}</button>')
        self.assertEqual(quality.assess(self.root)["status"], "PASS")
        old_snapshot = quality.snapshot(self.root, policy)
        report.write_text(report.read_text() + "\nChanged after review")
        self.assertNotEqual(old_snapshot, quality.snapshot(self.root, policy))
        self.assertEqual(quality.assess(self.root)["status"], "BLOCKED")
        decision["report_path"] = "../report.md"
        self.assertIsNotNone(quality.approval_problem(self.root, policy, decision))

    def test_invalid_plan_rejected(self):
        before = scorecard.capture(self.root)
        for mutate in [
            lambda p: p["skill_discovery"].update(queries=[]),
            lambda p: p["target"]["edges"][0].update(to="missing"),
            lambda p: p["changes"][0].update(method="codemod", tools=[]),
            lambda p: p["changes"][0].update(depends_on=["C2"]),
            lambda p: p.update(patterns=[]),
        ]:
            plan = copy.deepcopy(self.plan)
            mutate(plan)
            with self.assertRaises(ValueError):
                plan_report.render(plan, before)

    def test_configure_is_read_only(self):
        (self.root / "pyproject.toml").write_text("[project]\nname='fixture'\n")
        before = {p.relative_to(self.root) for p in self.root.rglob("*")}
        config = configure.collect(self.root)
        self.assertIn("Python", [p["name"] for p in config["profiles"]])
        self.assertTrue(any("AST" in query for query in config["search_queries"]))
        self.assertTrue(any("skill-discovery" in path for path in config["local_skill_paths"]))
        self.assertEqual(before, {p.relative_to(self.root) for p in self.root.rglob("*")})
        self.assertEqual(config["status"], "LOCAL_INVENTORY_ONLY")

    def test_agent_profile_from_manifest(self):
        (self.root / "pyproject.toml").write_text('[project]\ndependencies = ["langgraph", "ragas"]\n')
        config = configure.collect(self.root)
        agent = next(p for p in config["profiles"] if p["name"] == "AI agents / RAG")
        self.assertTrue(any("langgraph" in e for e in agent["evidence"]))
        self.assertTrue(any("MAST" in query for query in config["search_queries"]))
        self.assertEqual(len(config["agent_research_tracks"]), 16)

    def test_agent_research_matrix_complete(self):
        plan = copy.deepcopy(self.plan)
        ids = [t["id"] for t in json.loads((KIT / ".claude/engineering/agent-research-tracks.json").read_text())["tracks"]]
        plan["agent_research"] = [{"id":x,"candidates":"fixture","source":"fixture","decision":"DEFER","reason":"fixture"} for x in ids]
        before = scorecard.capture(self.root)
        self.assertIn("Agent architecture research decisions", plan_report.render(plan, before))
        plan["agent_research"].pop()
        with self.assertRaises(ValueError):
            plan_report.render(plan, before)

    def test_example_reproducible(self):
        before = json.loads((KIT / "examples/preimplementation-before.json").read_text())
        expected = (KIT / "examples/preimplementation-report.md").read_text()
        self.assertEqual(plan_report.render(self.plan, before) + "\n", expected)


if __name__ == "__main__":
    unittest.main()
