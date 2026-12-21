"""Regression checks for the planning and test evidence boundaries (#35 and #40)."""
import subprocess
import sys
import unittest

if __package__:
    from . import test_workflow
else:
    import test_workflow

import quality
import verification_quality
import workflow
import workflow_plan_lines


class PlanLineTests(unittest.TestCase):
    FIRST = "change|C1|First|page.html|manual|Add page|B1||test|"
    SECOND = "change|C2|Second|other.html|manual|Add another page|B1||test|"

    def start_plan(self):
        t = self.project = test_workflow.WorkflowTests()
        self.addCleanup(t.doCleanups)
        t.setUp()
        t.cli("init", "--profile", "Python")
        t.fill()
        contract = t.cli("plan")["plan_contract"]
        self.path = t.root / workflow.PLAN
        # Keep the real placeholder. The fixture supplies valid unrelated fields.
        t.plan["changes"] = quality.read_json(self.path)["changes"]
        workflow.write(self.path, t.plan)
        return contract["plan_lines"]

    def fill(self, *lines):
        t = self.project
        process = subprocess.run(
            [sys.executable, str(t.core / "workflow.py"), "--root", str(t.root), "fill", "--lines", "-"],
            input="\n".join(lines), capture_output=True, text=True, timeout=30
        )
        self.assertEqual(process.returncode, 0, process.stderr)

    def sealed_steps(self):
        t = self.project
        t.cli("review")
        self.assertEqual(t.cli("seal")["phase"], "APPROVAL")
        bundle = workflow.paths(t.root, workflow.load(t.root))[0]
        return quality.read_json(bundle)["plan"]["changes"]

    def test_two_legacy_lines_are_independent_and_seal(self):
        self.start_plan()
        self.fill(self.FIRST, self.SECOND)
        steps = self.sealed_steps()
        self.assertEqual([(s["id"], s["depends_on"]) for s in steps], [("C1", []), ("C2", [])])
        self.assertEqual(steps[1]["impacts"], ["unknown"])

    def test_forward_dependencies_survive_a_legacy_edit_and_reorder_at_review(self):
        contract = self.start_plan()
        self.fill("change|C3|Third|last.html|manual|Finish|B1||test||C1;C2",
                  self.SECOND + "|C1", self.FIRST)
        self.fill(self.SECOND.replace("Second", "Renamed"))
        steps = self.sealed_steps()
        self.assertEqual([(s["id"], s["depends_on"]) for s in steps],
                         [("C1", []), ("C2", ["C1"]), ("C3", ["C1", "C2"])])
        self.assertEqual(steps[1]["title"], "Renamed")
        self.assertIn("depends_on", contract["formats"]["change"])

    def test_clear_only_when_explicit_and_never_erase_manual_fields(self):
        plan = {"changes": [{"id": "C2", "risk": "high", "impacts": ["unknown"], "depends_on": ["C1"]}]}
        workflow_plan_lines.apply(plan, self.SECOND)
        self.assertEqual(plan["changes"][0]["depends_on"], ["C1"])
        workflow_plan_lines.apply(plan, self.SECOND + "|")
        self.assertEqual(plan["changes"][0]["depends_on"], [])
        self.assertEqual(plan["changes"][0]["risk"], "high")

    def test_bad_dependencies_block_review_and_seal_without_restarting(self):
        self.start_plan()
        for first, second, reason in (("C9", "", "not a step"), ("C1", "", "itself"), ("C2", "C1", "circle")):
            with self.subTest(first=first, second=second):
                self.fill(self.FIRST + "|" + first, self.SECOND + "|" + second)
                for command in ("review", "seal"):
                    self.assertIn(reason, self.project.cli(command, ok=False)["reason"])
                self.assertEqual(workflow.load(self.project.root)["phase"], "PLANNING")

    def test_repair_an_old_incomplete_step_by_id_without_losing_data(self):
        self.start_plan()
        self.fill(self.FIRST, self.SECOND)
        draft = quality.read_json(self.path)
        draft["changes"][1].pop("depends_on", None)
        draft["changes"][1]["risk"] = "medium"
        workflow.write(self.path, draft)
        error = self.project.cli("review", ok=False)
        self.assertIn("C2", error["reason"])
        self.assertIn("depends_on", error["reason"])
        self.assertNotIn("restart", error["reason"])
        self.fill(self.SECOND + "|C1")
        repaired = self.sealed_steps()[1]
        self.assertEqual((repaired["risk"], repaired["depends_on"]), ("medium", ["C1"]))


NATIVE = "test_sum.SumTests.test_adds"
NORTH = "north." + NATIVE
SOUTH = "south." + NATIVE
OTHER = "test_other.OtherTests.test_zero"


class EvidenceTests(unittest.TestCase):
    def validate(self, required, passed):
        verification_quality.validate_case_evidence(required, {
            "id": "unit", "metrics": {"tests_run": len(passed), "tests_failed": 0, "tests_skipped": 0},
            "cases": {"passed": passed}
        })

    def test_extra_pass_does_not_cover_a_missing_module(self):
        for required in ([NORTH, SOUTH], [NATIVE, NORTH], [NORTH]):
            with self.subTest(required=required), self.assertRaises(ValueError):
                self.validate(required, [NATIVE, OTHER])

    def test_a_test_root_alias_cannot_reuse_an_exact_match(self):
        for passed in ([NATIVE, OTHER], ["tests." + NATIVE, OTHER]):
            with self.subTest(passed=passed), self.assertRaises(ValueError):
                self.validate([NATIVE, "tests." + NATIVE], passed)

    def test_exact_native_ids_are_independent_of_order(self):
        self.validate([NORTH, SOUTH], [SOUTH, OTHER, NORTH])
        self.validate([NATIVE, "tests." + NATIVE], ["tests." + NATIVE, NATIVE])

    def test_verify_and_final_gate_require_both_real_tests(self):
        t = test_workflow.WorkflowTests()
        self.addCleanup(t.doCleanups)
        t.setUp()
        t.policy["commands"] = []
        workflow.write(t.core / "policy.json", t.policy)
        t.cli("init", "--profile", "Python")
        t.cli("add-test-check", "--name", "unit")
        t.fill()
        t.cli("plan")
        plan = t.plan
        plan["changes"] = plan["changes"][:1]
        plan["changes"][0].update(paths=["tests/"], check_ids=["unit"])
        testing = plan["testing"]
        testing["frameworks"][0]["check_ids"] = ["unit"]
        base = testing["cases"][0]
        testing["cases"] = [
            dict(base, id="TC1", check_id="unit", test_ref=NORTH, scenario="Add in north"),
            dict(base, id="TC2", check_id="unit", test_ref=SOUTH, scenario="Add in south")
        ]
        workflow.write(t.root / workflow.PLAN, plan)
        sealed = t.cli("seal")
        decision = dict(sealed["human_decision_fields"], approved_by="fixture human",
                        reviewed_decision_ids=sealed["required_decision_ids"])
        t.approve(decision)
        t.cli("start", "C1")
        tests = t.root / "tests"
        tests.mkdir()
        source = ("import unittest\nclass SumTests(unittest.TestCase):\n"
                  "    def test_adds(self):\n        self.assertEqual(1 + 2, 3)\n")
        single = tests / "test_sum.py"
        single.write_text(source, encoding="utf-8")
        self.assertIn("passing evidence", t.cli("verify", "C1", ok=False)["reason"])
        state = workflow.load(t.root)
        self.assertEqual(state["phase"], "EXECUTING")
        self.assertFalse(state["completed"])
        incomplete = state["active"]["last_attempt"]
        self.assertEqual(incomplete[0]["cases"]["passed"], [NATIVE])
        self.assertIn("passing evidence", workflow.final_case_problem(t.root, decision, incomplete))
        single.unlink()
        for module in ("north", "south"):
            folder = tests / module
            folder.mkdir()
            (folder / "__init__.py").touch()
            (folder / "test_sum.py").write_text(source, encoding="utf-8")
        self.assertEqual(t.cli("verify", "C1")["phase"], "VALIDATION")
        self.assertEqual(t.cli("finish")["phase"], "COMPLETE")
        final = quality.assess(t.root)
        self.assertEqual(final["status"], "PASS")
        self.assertCountEqual(final["commands"][0]["cases"]["passed"], [NORTH, SOUTH])
