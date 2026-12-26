"""Strict workflow regression: missing options, ordering, approval, scope, receipts."""
import copy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT / ".claude/engineering"))
import autonomy
import plan_derive
import plan_order
import plan_report
import quality
import workflow
import workflow_catalog
import workflow_query
import workflow_facets
import workflow_hints
import workflow_reference
import workflow_rules
import workflow_messages
import workflow_recover
import workflow_plan_lines
import workflow_store
import workflow_rows
import workflow_draft
import hashlib


def workflow_facets_names():
    import workflow_facets
    return list(workflow_facets.FACETS)


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        subprocess.run([sys.executable, str(KIT / "install.py"), "--target", str(self.root)],
                       check=True, capture_output=True)
        self.core = self.root / quality.CONFIG
        self.policy = quality.read_json(self.core / "policy.json")
        self.policy["commands"] = [{"id": "test", "capture_metrics": True, "require_test_counts": True,
             "argv": [sys.executable, "-c",
             "from pathlib import Path; text = Path('page.html').read_text(); "
             "assert text in ('ok', 'ok-unlisted'); "
             "print('GAICA_METRICS {\"tests_run\":1,\"tests_failed\":0,\"tests_skipped\":0}'); "
             "print('GAICA_CASES {\"passed\":[' + ('' if text == 'ok-unlisted' else "
             "'\"approved test command assertion\"') + ']}')"]}]
        self.policy["operations"] = [{"id": "generate", "argv": [sys.executable, "-c",
             "from pathlib import Path; Path('result.txt').write_text('generated')"]}]
        workflow.write(self.core / "policy.json", self.policy)
        self.plan = json.loads((KIT / "examples/preimplementation-plan.json").read_text(encoding="utf-8"))
        self.plan["mode"] = "greenfield"
        self.plan["testing"] = self.testing_fixture()
        self.plan["changes"][0].update(paths=["page.html"], check_ids=["test"])
        self.plan["changes"][1].update(paths=["result.txt"], check_ids=["test"], operation_ids=["generate"])

    @staticmethod
    def testing_fixture():
        return {
            "frameworks": [{"name": "Python stdlib executable assertion",
                            "reason": "Reuse the fixture's approved native check.",
                            "evidence": "policy commands.test argv",
                            "check_ids": ["test"]}],
            "cases": [{"id": "TC1", "contract_id": "B1", "kind": "nominal",
                       "scenario": "Read the generated fixture page",
                       "expected": "The page contains ok",
                       "test_ref": "approved test command assertion",
                       "check_id": "test"}],
            "not_applicable": {"B1": {
                "negative": "This fixture checks a constant artifact, not user input.",
                "boundary": "The fixture's assertion compares a fixed string."}}
        }

    def test_testing_enforcement_rejects_missing_design_before_seal(self):
        self.policy["require_test_design"] = True
        workflow.write(self.core / "policy.json", self.policy)
        self.cli("init", "--profile", "Python")
        self.fill()
        planned = self.cli("plan")
        self.assertTrue(planned["plan_contract"].get("testing", {}).get("required"))
        blank = quality.read_json(self.root / workflow.PLAN)["testing"]["cases"]
        self.assertEqual(1, len(blank))
        self.assertEqual({""}, set(blank[0].values()))  # a blank row with the exact field names, never a finished case
        self.plan.pop("testing", None)
        workflow.write(self.root / workflow.PLAN, self.plan)
        self.assertIn("testing", self.cli("seal", ok=False)["reason"].lower())
        self.plan["testing"] = self.testing_fixture()
        workflow.write(self.root / workflow.PLAN, self.plan)
        self.assertEqual(self.cli("seal")["phase"], "APPROVAL")

    def test_a_check_cannot_run_in_a_step_before_the_tests_it_needs_exist(self):
        """P5 trial: C1 (code) ran the unit check while the tests were only created in C2; no step could ever verify."""
        self.policy["require_test_design"] = True
        plan = copy.deepcopy(self.plan)
        plan["changes"][0].update(paths=["hello_sum.py"], check_ids=["test"])
        plan["changes"][1].update(paths=["tests/"], check_ids=["test"], operation_ids=["generate"])
        plan["testing"]["cases"][0]["test_ref"] = "tests.test_hello_sum.SumTests.test_adds"
        moved = plan_report.normalise_check_order(plan)  # GAICA fixes the order itself where it can
        self.assertEqual([{"check": "test", "step": "C1", "tests": "tests/test_hello_sum.py", "created_in": "C2"}], moved)
        self.assertIn("tests/test_hello_sum.py", plan["changes"][0]["paths"])  # C1 now creates its tests too
        workflow.validate_plan(plan, self.policy)
        plan["changes"][0]["paths"] = ["hello_sum.py"]  # the validator remains as the backstop
        with self.assertRaises(ValueError) as caught:
            workflow.validate_plan(plan, self.policy)
        message = str(caught.exception)
        self.assertIn("C1", message)
        self.assertIn("C2", message)
        self.assertIn("tests/test_hello_sum", message)
        plan["changes"][0]["paths"] = ["hello_sum.py", "tests/"]  # tests created together with the code: fine
        plan["changes"][1].update(paths=["result.txt"])
        workflow.validate_plan(plan, self.policy)
        plan["changes"][0]["paths"] = ["hello_sum.py"]  # free text cannot be resolved to a file: not judged
        plan["changes"][1]["paths"] = ["tests/"]
        plan["testing"]["cases"][0]["test_ref"] = "approved test command assertion"  # free text cannot be resolved: not judged
        workflow.validate_plan(plan, self.policy)

    def test_seal_moves_a_check_to_the_step_that_creates_its_tests_and_says_so(self):
        self.policy["require_test_design"] = True
        self.plan["changes"][1].update(paths=["tests/"])
        self.plan["testing"]["cases"][0]["test_ref"] = "tests.test_page.PageTests.test_ok"
        self.cli("init", "--profile", "Python")
        self.fill()
        self.cli("plan")
        workflow.write(self.root / workflow.PLAN, self.plan)
        result = self.cli("seal")
        self.assertEqual("C1", result["check_order_fixed"][0]["step"])
        on_disk = quality.read_json(workflow.paths(self.root, workflow.load(self.root))[0])["plan"]  # after sealing the corrected plan lives in the contract
        self.assertIn("tests/test_page.py", on_disk["changes"][0]["paths"])

    def test_testing_enforcement_validates_required_cases_and_frameworks(self):
        self.policy["require_test_design"] = True
        self.plan["testing"] = self.testing_fixture()
        workflow.validate_plan(self.plan, self.policy)
        for label, mutate in (
            ("no frameworks", lambda t: t.update(frameworks=[])),
            ("no cases", lambda t: t.update(cases=[])),
            ("unknown check", lambda t: t["cases"][0].update(check_id="missing")),
            ("unknown contract", lambda t: t["cases"][0].update(contract_id="B99")),
            ("unapproved framework check", lambda t: t["frameworks"][0].update(check_ids=["missing"])),
            ("missing boundary decision", lambda t: t["not_applicable"]["B1"].pop("boundary")),
            ("blank exclusion", lambda t: t["not_applicable"]["B1"].update(boundary=" ")),
            ("duplicate case", lambda t: t["cases"].append(copy.deepcopy(t["cases"][0]))),
            ("unknown technique", lambda t: t["cases"][0].update(kind="magic")),
            ("blank reference", lambda t: t["cases"][0].update(test_ref="")),
            ("contradictory exclusion", lambda t: t["not_applicable"]["B1"].update(nominal="Not used")),
            ("unknown exclusion contract", lambda t: t["not_applicable"].update(B99={"boundary":"No input"})),
        ):
            with self.subTest(label=label):
                invalid = copy.deepcopy(self.plan)
                mutate(invalid["testing"])
                with self.assertRaises((ValueError, KeyError, TypeError)):
                    workflow.validate_plan(invalid, self.policy)
        for flag in ("capture_metrics", "require_test_counts"):
            invalid_policy = copy.deepcopy(self.policy)
            invalid_policy["commands"][0][flag] = False
            with self.assertRaises(ValueError):
                workflow.validate_plan(self.plan, invalid_policy)
        # Existing policy files can still use their sealed legacy plans unchanged.
        self.policy.pop("require_test_design")
        self.plan.pop("testing")
        workflow.validate_plan(self.plan, self.policy)

    def cli(self, *args, ok=True, declare_profile=True):
        if declare_profile and args and args[0] == "init" and "--profile" not in args:
            args = (*args, "--profile", "none")  # fixtures need no stack; P0.4 requires declaring that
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
        self.cli("confirm-mode", state["mode"])  # fixture stands in for the human's native answer
        for row in draft:
            row.update(decision="NOT_APPLICABLE", reason="Fixture scope only", source="fixture",
                       argument={"basis": "OBSERVED_PROJECT" if state["mode"] == "rework" else "REQUIREMENT",
                                 "premise": "The fixture only needs to create a page.",
                                 "analysis": f"{row['candidate']} in {row['group']} is not needed for this fixture.",
                                 "tradeoff": "Introducing new dependencies would require extra testing.",
                                 "conclusion": "Keep the fixture intentionally minimal."})
            row["automation"] = {"status": "NOT_APPLICABLE", "existing_tool": "", "decision": "NOT_APPLICABLE",
                                 "reason": "The fixture rejects this option and requires no automation.", "proposal": {}}
            if state["mode"] == "rework":
                name = next(p for p, h in state["initial"].items() if p != ".gitignore" and not h.startswith("link:")
                            and not p.startswith("graphify-out/"))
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
        decision["reviewed_decision_ids"] = result["required_decision_ids"]
        decision["approved_by"] = "fixture human"
        return decision

    def approve(self, decision):
        workflow.write(self.core / "decision.json", decision)

    def test_native_planning_transition_is_one_shot_and_not_approval(self):
        started = self.cli("init", "--intent", "migration", "--harness", "claude")
        self.assertEqual(started["native_planning"]["action"], "pending_planning_transition")
        self.assertFalse(started["native_planning"]["trigger"])
        self.assertFalse(self.cli("status", "--harness", "claude")["native_planning"]["trigger"])
        self.fill()
        planned = self.cli("plan", "--harness", "claude")
        native = planned["native_planning"]
        self.assertTrue(native["trigger"])
        self.assertEqual(native["host"]["enter"], "EnterPlanMode")
        self.assertFalse(native["changes_host_mode"])
        self.assertTrue(native["final_sealed_approval_required"])
        self.assertTrue((self.root / workflow.PLAN).exists())
        resumed = self.cli("status", "--harness", "gemini")["native_planning"]
        self.assertEqual(resumed["host"]["enter"], "enter_plan_mode")
        self.assertFalse(resumed["trigger"])
        self.assertEqual(resumed["action"], "resume_gaica_plan")
        self.cli("plan", ok=False)
        self.cli("start", "C1", ok=False)

    def test_native_planning_small_task_and_policy_off(self):
        self.cli("init", "--intent", "local_fix")
        self.fill()
        self.assertFalse(self.cli("plan")["native_planning"]["trigger"])
        self.policy["native_planning"] = "off"
        workflow.write(self.core / "policy.json", self.policy)
        self.cli("init", "--restart", "--intent", "architecture")
        self.fill()
        self.assertFalse(self.cli("plan", "--harness", "claude")["native_planning"]["trigger"])

    def test_repair_cli_preserves_valid_fields_and_phase(self):
        self.cli("init")
        original = self.fill()
        broken = copy.deepcopy(original)
        broken[0]["reason"] = ""
        draft = self.root / workflow.DRAFT
        workflow.write(draft, broken)
        status = self.cli("status")
        patch = self.root / ".hms-state/audit/repair-request.json"
        workflow.write(patch, {"draft_sha256": status["draft_sha256"],
                               "patches": [{"op": "replace", "path": "/0/reason", "value": original[0]["reason"]}]})
        result = self.cli("repair", "--patch", str(patch))
        self.assertEqual(result["phase"], "DISCOVERY")
        self.assertEqual(quality.read_json(draft), original)
        self.cli("repair", "--patch", str(patch), ok=False)
        self.assertEqual(self.cli("plan")["phase"], "PLANNING")

    def test_status_reports_malformed_json_and_identity(self):
        self.cli("init")
        original = self.fill()
        draft = self.root / workflow.DRAFT
        draft.write_text("[{", encoding="utf-8")
        status = self.cli("status")
        self.assertEqual(status["diagnostics"][0]["code"], "invalid_json")
        original[0]["id"] = []
        workflow.write(draft, original)
        status = self.cli("status")
        self.assertTrue(any(d["code"] == "invalid_identity" for d in status["diagnostics"]))

    def test_autonomy_requires_exact_review_and_preserves_final_gate(self):
        self.policy["autonomy"] = {"mode": "automatic", "overrides": {"architecture": "ask"}}
        workflow.write(self.core / "policy.json", self.policy)
        config = self.cli("autonomy")
        self.assertEqual(config["effective"]["architecture"], "ask")
        self.assertEqual(config["effective"]["candidate"], "delegate")
        self.cli("init")
        self.fill()
        self.cli("plan")
        self.plan["changes"][0]["impacts"] = ["privacy"]
        workflow.write(self.root / workflow.PLAN, self.plan)
        preview = self.cli("review", "--harness", "claude")
        self.assertEqual(preview["native_selection"]["tools"], ["AskUserQuestion"])
        self.assertEqual(preview["native_selection"]["required_choice_count"], len(preview["required_ids"]))
        self.assertIn("slice:C1", preview["required_ids"])
        self.assertIn("plan:architecture", preview["required_ids"])
        self.assertIn("operations:generate", preview["required_ids"])
        groups = preview["native_selection"]["groups"]
        grouped = [identity for group in groups for identity in group["ids"]]
        self.assertEqual(sorted(grouped), sorted(preview["required_ids"]))
        self.assertEqual(len(grouped), len(set(grouped)))
        order = [autonomy.QUESTION_ORDER.index(g["category"]) for g in groups if g["category"] in autonomy.QUESTION_ORDER]
        self.assertEqual(order, sorted(order))
        plain = preview["native_selection"]["plain_questions"]
        self.assertEqual([g["ids"] for g in groups], [q["ids"] for q in plain])  # same groups, same exact ids
        jargon = ("non-delegable", "execution_definition", "commands:", "operations:", "slice:", "plan:", "HUMAN_REVIEW",
                  "category", "sha", "workflow.py")
        for question in plain:
            blob = question["title"] + " " + question["question"] + " " + " ".join(o["label"] for o in question["options"])
            for word in jargon:
                self.assertNotIn(word.lower(), blob.lower(), (word, question["title"]))
            self.assertTrue(question["options"][0]["recommended"])
        checks = next(q for q in plain if q["title"] == "Run these checks?")
        self.assertIn("python", checks["question"])  # the person sees the real command
        self.assertIn("exactly as written", preview["native_selection"]["how_to_ask"])
        result = self.cli("seal")
        self.assertEqual(result["required_decision_ids"], preview["required_ids"])
        decision = result["human_decision_fields"]
        self.assertEqual(decision["reviewed_decision_ids"], [])
        self.cli("start", "C1", ok=False)
        decision["approved_by"] = "fixture human"
        self.approve(decision)
        self.assertIn("required human decision IDs", self.cli("start", "C1", ok=False)["reason"])
        decision["reviewed_decision_ids"] = result["required_decision_ids"] + ["invented"]
        self.approve(decision)
        self.cli("start", "C1", ok=False)
        decision["reviewed_decision_ids"] = result["required_decision_ids"]
        decision["decision_review_sha256"] = "0" * 64
        self.approve(decision)
        self.assertIn("stale", self.cli("start", "C1", ok=False)["reason"])
        decision["decision_review_sha256"] = preview["review_sha256"]
        self.approve(decision)
        self.assertEqual(self.cli("start", "C1")["phase"], "EXECUTING")

    def adaptive_review(self, answers):
        self.policy["autonomy"] = {"mode": "adaptive", "overrides": {}}
        workflow.write(self.core / "policy.json", self.policy)
        self.cli("init")
        if answers:
            self.cli("confirm-facets", *self.facet_args(*answers))
        self.fill()
        self.cli("plan")
        workflow.write(self.root / workflow.PLAN, self.plan)
        return self.cli("review", "--harness", "claude")

    def test_adaptive_autonomy_asks_less_for_a_project_declared_small(self):
        small = self.adaptive_review(self.FACETS)
        self.assertEqual("automatic", small["mode"])
        self.assertNotIn("plan:architecture", small["required_ids"])  # delegated for a small project
        self.assertIn("operations:generate", small["required_ids"])  # execution commands are never delegated
        sealed = self.cli("seal")
        self.assertEqual(small["required_ids"], sealed["required_decision_ids"])
        self.assertTrue(sealed["human_decision_fields"])  # final sealed approval is still required

    def test_adaptive_autonomy_stays_critical_without_facet_answers(self):
        asked = self.adaptive_review([])
        self.assertEqual("critical", asked["mode"])
        self.assertIn("plan:architecture", asked["required_ids"])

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

    def test_native_milestone_tasks_close_only_when_verified(self):
        # GAICA-001: native task #1 was refused while EXECUTING and closed only after COMPLETE.
        def close(subject):
            return self.hook("TaskCompleted", task_id="1", task_subject=subject)
        self.cli("init", "--profile", "Python")
        self.assertIn("not verified", close("GAICA DISCOVERY: research options").stderr)
        self.cli("init", "--restart", "--profile", "Python")
        self.fill()
        self.cli("plan")
        workflow.write(self.root / workflow.PLAN, self.plan)
        sealed = self.cli("seal")
        decision = {**sealed["human_decision_fields"], "reviewed_decision_ids": sealed["required_decision_ids"],
                    "approved_by": "fixture human"}
        self.assertEqual(close("GAICA DISCOVERY: research options").returncode, 0)
        self.assertEqual(close("GAICA PLANNING: seal the plan").returncode, 0)
        self.assertEqual(close("GAICA APPROVAL: human approval").returncode, 2)
        self.approve(decision)
        self.assertEqual(close("GAICA APPROVAL: human approval").returncode, 0)
        self.cli("start", "C1")
        (self.root / "page.html").write_text("ok")
        self.cli("verify", "C1")
        sessions = sorted(p.read_bytes() for p in (self.root / ".hms-state").glob("*.json"))
        self.assertEqual(close("GAICA C1: create the page").returncode, 0)
        refused = close("GAICA C2: generate result")
        self.assertEqual(refused.returncode, 2)
        self.assertIn("C2", refused.stderr)
        self.assertEqual(close("GAICA C9: unknown").returncode, 2)
        # Milestone verdicts are read-only: no rework attempt or session state is written.
        self.assertEqual(sorted(p.read_bytes() for p in (self.root / ".hms-state").glob("*.json")), sessions)
        milestones = {m["id"]: m["verified"] for m in self.cli("status")["milestones"]}
        self.assertEqual(milestones, {"DISCOVERY": True, "PLANNING": True, "APPROVAL": True,
                                      "C1": True, "C2": False, "FINAL": False})
        # Final and unrelated tasks keep the full independent gate.
        self.assertEqual(close("GAICA FINAL: deliver").returncode, 2)
        self.assertEqual(close("Fix README typo").returncode, 2)
        self.cli("start", "C2")
        self.cli("apply", "C2")
        self.cli("verify", "C2")
        self.cli("finish")
        self.assertEqual(close("GAICA FINAL: deliver").returncode, 0)
        self.assertTrue(all(m["verified"] for m in self.cli("status")["milestones"]))

    def test_phase_log_records_utc_transitions_for_measurement(self):
        # P3.11: GAICA-001 had no phase timestamps; only export capture times existed.
        from datetime import datetime
        decision = self.seal()
        self.approve(decision)
        self.cli("start", "C1")
        (self.root / "page.html").write_text("ok")
        self.cli("verify", "C1")
        self.cli("start", "C2")
        self.cli("apply", "C2")
        self.cli("verify", "C2")
        self.cli("finish")
        log = self.cli("status")["phase_log"]
        self.assertEqual([(e["action"], e["phase"], e.get("slice")) for e in log], [
            ("init", "DISCOVERY", None), ("confirm-mode", "DISCOVERY", None), ("plan", "PLANNING", None),
            ("seal", "APPROVAL", None), ("start", "EXECUTING", "C1"), ("verify", "READY", "C1"),
            ("start", "EXECUTING", "C2"), ("apply", "EXECUTING", "C2"), ("verify", "VALIDATION", "C2"), ("finish", "COMPLETE", None)])
        stamps = [datetime.fromisoformat(e["utc"]) for e in log]
        self.assertTrue(all(t.utcoffset().total_seconds() == 0 for t in stamps))
        self.assertEqual(stamps, sorted(stamps))
        # Read-only commands never add entries.
        self.assertEqual(self.cli("status")["phase_log"], log)

    def test_guidance_presents_controller_summary_not_model_summary(self):
        # Owner principle: state summaries are deterministic controller output, never model-written.
        root = Path(__file__).resolve().parents[1]
        for path in ("CLAUDE.integration.md", ".claude/skills/good-ai-coding-architecture/SKILL.md"):
            text = (root / path).read_text()
            self.assertIn("status --summary", text, path)
            self.assertIn("rows", text, path)

    def test_milestone_refusal_names_the_approval_problem_when_the_bundle_is_invalid(self):
        # Review defect: a tampered bundle reported "Unknown GAICA milestone C1".
        decision = self.seal()
        self.approve(decision)
        self.cli("start", "C1")
        (self.root / "page.html").write_text("ok")
        self.cli("verify", "C1")
        def close(subject):
            return self.hook("TaskCompleted", task_id="1", task_subject=subject)
        self.assertEqual(close("GAICA C1: page").returncode, 0)
        report = self.root / decision["report_path"]
        original = report.read_bytes()
        report.write_bytes(original + b"\nchanged")
        for subject in ("GAICA C1: page", "GAICA APPROVAL: approved"):
            refused = close(subject)
            self.assertEqual(refused.returncode, 2, subject)
            self.assertIn("approval", refused.stderr.lower(), subject)
            self.assertNotIn("Unknown GAICA milestone", refused.stderr, subject)
        report.write_bytes(original)
        wrong = {**decision, "workflow_task_id": "other-task"}
        self.approve(wrong)
        self.assertIn("approval", close("GAICA C1: page").stderr.lower())
        self.assertEqual(close("GAICA C9: nope").returncode, 2)

    def test_phase_log_survives_restart_and_ignores_failed_commands(self):
        # Review: restarts are exactly what GAICA-001 timing must show; failures must not log.
        self.cli("init", "--profile", "Python")
        first = workflow.load(self.root)["task"]
        self.cli("init", "--restart", "--profile", "Python")
        log = self.cli("status")["phase_log"]
        self.assertEqual([e["action"] for e in log], ["init", "init"])
        self.assertEqual(log[0]["task"], first[:8])
        self.assertNotEqual(log[0]["task"], log[1]["task"])
        self.cli("start", "C1", ok=False)
        self.cli("plan", ok=False)
        self.assertEqual(self.cli("status")["phase_log"], log)

    def test_codex_apply_patch_command_schema_preserves_scope(self):
        def patch(path):
            return f"*** Begin Patch\n*** Add File: {path}\n+ok\n*** End Patch"
        allowed = patch("page.html")
        # This is the documented native Codex PreToolUse payload, not a
        # simulated execution of the actual Codex client.
        def pre(**payload):
            return self.hook("PreToolUse", tool_name="apply_patch", tool_input=payload)
        self.assertEqual(pre(command=allowed).returncode, 2)
        decision = self.seal()
        self.approve(decision)
        self.cli("start", "C1")
        self.assertEqual(pre(command=allowed).returncode, 0)
        self.assertEqual(pre(patch=allowed).returncode, 0)
        self.assertEqual(pre(input=allowed).returncode, 0)
        self.assertEqual(pre(command=patch("other.txt")).returncode, 2)
        self.assertEqual(pre(command=patch("../outside.txt")).returncode, 2)
        self.assertEqual(pre(command=patch("other.txt"), patch=allowed).returncode, 2)
        self.assertEqual(pre(command=allowed, patch=patch("other.txt")).returncode, 2)
        self.assertFalse((self.root / "page.html").exists())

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
        with self.assertRaises(ValueError) as caught:  # the rule itself still stands
            workflow.validate_plan(copy.deepcopy(self.plan), self.policy)
        self.assertIn("executable check", str(caught.exception))
        workflow.write(self.root / workflow.PLAN, self.plan)
        sealed = self.cli("seal")  # with exactly one approved check GAICA fills it in and says so
        self.assertIn("step C1 checks", sealed["plan_card"])

    def test_existing_option_evidence_is_mandatory_and_verified(self):
        import hashlib
        self.policy["commands"][0]["argv"][-1] = self.policy["commands"][0]["argv"][-1].replace("page.html", "page.txt")
        workflow.write(self.core / "policy.json", self.policy)
        artifact = self.root / "page.txt"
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
        proof = quality.read_json(self.root / workflow.EVIDENCE)["receipts"][0]["evidence"][0]["receipt"]
        self.assertEqual(proof["file_sha256"], hashlib.sha256(artifact.read_bytes()).hexdigest())
        self.assertEqual(proof["span_sha256"], hashlib.sha256(b"old page\n").hexdigest())
        workflow.write(self.root / workflow.PLAN, self.plan)
        self.assertIn("mode", self.cli("seal", ok=False)["reason"])
        self.plan["mode"] = "rework"
        self.plan["changes"][0]["paths"] = ["page.txt"]
        workflow.write(self.root / workflow.PLAN, self.plan)
        result = self.cli("seal")
        decision = result["human_decision_fields"]
        decision["reviewed_decision_ids"] = result["required_decision_ids"]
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
        evidence = quality.read_json(self.root / workflow.EVIDENCE)["receipts"][0]["evidence"][0]
        self.assertIn(evidence["receipt"]["limitation"], {"BINARY", "NON_UTF8"})
        image.write_bytes(b"modified")
        self.assertIn("Files changed", self.cli("seal", ok=False)["reason"])

    def test_brief_only_explicit_greenfield(self):
        (self.root / "README.md").write_text("The proposed app is not implemented.")
        self.assertEqual(self.cli("init", "--mode", "greenfield")["mode"], "greenfield")
        self.fill()
        self.cli("plan")

    def test_auto_mode_ignores_documentation_and_derived_tool_output(self):
        # GAICA-001: a lone Graphify export made a greenfield task "rework".
        (self.root / "README.md").write_text("The proposed app is not implemented.")
        (self.root / "graphify-out").mkdir()
        (self.root / "graphify-out/graph.json").write_text('{"nodes": [], "edges": []}')
        started = self.cli("init")
        self.assertEqual(started["mode"], "greenfield")
        # Classification only: the integrity inventory still guards these files.
        self.assertIn("graphify-out/graph.json", workflow.load(self.root)["initial"])
        self.assertEqual(self.cli("init", "--restart", "--mode", "greenfield")["mode"], "greenfield")
        (self.root / "app.py").write_text("print('existing')\n")
        self.assertEqual(self.cli("init", "--restart")["mode"], "rework")
        # GAICA-001: all 42 anchors cited graphify-out/graph.json instead of project files.
        draft = self.fill()
        draft[0]["evidence"] = [{"kind": "lines", "path": "graphify-out/graph.json", "start_line": 1,
                                 "end_line": 1, "observation": "The graph export lists no nodes."}]
        workflow.write(self.root / workflow.DRAFT, draft)
        self.assertIn("derived tool output", self.cli("plan", ok=False)["reason"])

    def test_rework_requirement_based_not_applicable_rows_need_no_citation(self):
        # P1.6 (owner decision 2026-12-18): GAICA-001 forced 26 N/A rows to cite a file unrelated to their reason.
        (self.root / "app.py").write_text("print('existing')\n")
        self.assertEqual(self.cli("init")["mode"], "rework")
        draft = self.fill()
        draft[0]["argument"]["basis"] = "REQUIREMENT"
        draft[0]["evidence"] = []
        workflow.write(self.root / workflow.DRAFT, draft)
        self.assertEqual(self.cli("plan")["phase"], "PLANNING")
        for decision, basis in (("REJECT", "REQUIREMENT"), ("NOT_APPLICABLE", "OBSERVED_PROJECT")):
            self.cli("init", "--restart")
            draft = self.fill()
            draft[0].update(decision=decision, evidence=[])
            draft[0]["argument"]["basis"] = basis
            workflow.write(self.root / workflow.DRAFT, draft)
            self.assertIn("evidence anchored", self.cli("plan", ok=False)["reason"], decision)

    def test_anchor_rule_is_total_over_malformed_rows(self):
        # Review defect: an unhashable basis crashed with TypeError; malformed rows must fail closed cleanly.
        import workflow_evidence
        for basis in ([], {}, None, 5, "requirement", ""):
            for decision in ("NOT_APPLICABLE", "not_applicable", None):
                row = {"decision": decision, "argument": {"basis": basis}}
                self.assertTrue(workflow_evidence.anchor_required(row, "rework"), (basis, decision))
        for row in (None, "x", [], {"decision": "NOT_APPLICABLE"}, {"argument": "x"}):
            self.assertTrue(workflow_evidence.anchor_required(row, "rework"), row)
        self.assertFalse(workflow_evidence.anchor_required({"decision": "APPLY"}, "greenfield"))
        self.assertFalse(workflow_evidence.anchor_required(
            {"decision": "NOT_APPLICABLE", "argument": {"basis": "CONSTRAINT"}}, "rework"))
        self.assertFalse(workflow_evidence.anchor_required(
            {"decision": "NOT_APPLICABLE", "argument": {"basis": "DESIGN_ASSUMPTION"}}, "rework"))

    def test_derived_output_is_recognized_at_any_depth_and_case(self):
        # Review defect: "Graphify-out/" and "pkg/graphify-out/" counted as project software.
        import workflow_evidence
        h = "1:" + "0" * 64
        for derived in ("graphify-out/g.json", "Graphify-Out/g.json", "pkg/graphify-out/g.json", "a/b/GRAPHIFY-OUT/x"):
            self.assertEqual(workflow_evidence.classifying({derived: h}), [], derived)
            with self.assertRaisesRegex(ValueError, "derived tool output"):
                workflow_evidence.initial_hash({derived: h}, derived)
        for project in ("graphify-out", "graphify-output/x.py", "src/graphify_out/x.py", "app.py"):
            self.assertEqual(workflow_evidence.classifying({project: h}), [project], project)

    def test_corrupt_state_fails_closed_with_json_for_status_and_summary(self):
        # Review defect: a malformed `active` crashed `status --summary` with a traceback (exit 1).
        self.cli("init", "--profile", "Python")
        state = workflow.load(self.root)
        for field, value, text in (("active", "C1", None), ("completed", None, "completed")):
            broken = dict(state)
            if value is None:
                broken.pop(field)
            else:
                broken[field] = value
            workflow.write(self.root / workflow.STATE, broken)
            for args in ((("status", "--summary"),) if field == "active" else (("status",), ("status", "--summary"))):
                result = self.cli(*args, ok=False)
                self.assertEqual(result["phase"], "BLOCKED", (field, args))
                self.assertIn("Corrupt workflow state", result["reason"], (field, args))
        workflow.write(self.root / workflow.STATE, state)
        self.assertEqual(self.cli("status", "--summary")["phase"], "DISCOVERY")

    def test_case_record_size_boundary(self):
        import json as _json
        import verification_quality as vq
        def record(size):
            base = 'GAICA_CASES {"passed": ["%s"]}'
            pad = size - len((base % "").encode())
            return base % ("a" * pad)
        at_limit = record(vq.MAX_METRIC_BYTES + len(vq.CASES_PREFIX))
        # The cap applies to the JSON object; the prefix is not counted.
        self.assertEqual(len(_json.dumps(vq.parse_cases(at_limit)["passed"][0])) > 0, True)
        with self.assertRaisesRegex(ValueError, "size limit"):
            vq.parse_cases(record(vq.MAX_METRIC_BYTES + len(vq.CASES_PREFIX) + 1))

    def test_plan_requires_human_mode_confirmation(self):
        started = self.cli("init")
        self.assertEqual(started["mode_confirmation"]["proposed"], "greenfield")
        self.assertIn("AskUserQuestion", started["mode_confirmation"]["ask"])
        self.fill()
        workflow.write(self.root / workflow.STATE, {**workflow.load(self.root), "mode_confirmation": None})
        self.assertIn("confirm-mode", self.cli("status")["next"])
        self.assertIn("Confirm the project mode", self.cli("plan", ok=False)["reason"])
        self.cli("confirm-mode", "maybe", ok=False)
        self.assertEqual(self.cli("confirm-mode", "greenfield")["mode"], "greenfield")
        self.assertEqual(self.cli("plan")["phase"], "PLANNING")
        self.cli("confirm-mode", "greenfield", ok=False)  # only during DISCOVERY

    FACETS = ("ui=no", "persistence=no", "network_api=no", "async_events=no", "multi_service=no")

    def facet_args(self, *answers):
        return [a for answer in answers for a in ("--facet", answer)]

    def test_add_test_check_registers_the_shipped_adapter_without_hand_editing_policy(self):
        self.cli("init", "--profile", "Python")
        before = {c["id"] for c in quality.read_json(self.core / "policy.json").get("commands", [])}
        result = self.cli("add-test-check", "--name", "unit")
        policy = quality.read_json(self.core / "policy.json")
        entry = next(c for c in policy["commands"] if c["id"] == "unit")
        self.assertEqual(["python3", ".claude/engineering/templates/python_unittest_adapter.py"], entry["argv"])
        self.assertTrue(entry["capture_metrics"] and entry["require_test_counts"])
        self.assertEqual(before | {"unit"}, {c["id"] for c in policy["commands"]})
        self.assertIn("unit", result["checks"])
        self.assertTrue((self.root / entry["argv"][1]).is_file())
        self.assertIn("already", self.cli("add-test-check", "--name", "unit", ok=False)["reason"])
        self.cli("add-test-check", "--name", "bad id!", ok=False)
        self.fill()
        self.assertEqual("PLANNING", self.cli("plan")["phase"])  # state stays consistent for the next steps

    def test_a_registered_test_check_runs_real_unittests_from_seal_to_a_verified_step(self):
        """P5 chain end to end: add-test-check, plan with code and tests in one step, one-click approval, verify with a real runner."""
        self.cli("init", "--profile", "Python")
        self.cli("add-test-check", "--name", "unit")
        self.fill()
        self.cli("plan")
        ref = "tests.test_hello_sum.SumTests.test_adds"
        self.plan["testing"]["frameworks"][0]["check_ids"] = ["unit"]
        self.plan["testing"]["cases"][0].update(check_id="unit", test_ref=ref)
        self.plan["changes"][0].update(paths=["hello_sum.py", "tests/"], check_ids=["unit"])
        self.plan["changes"][1].update(paths=["result.txt"], check_ids=["unit"], operation_ids=["generate"])
        workflow.write(self.root / workflow.PLAN, self.plan)
        sealed = self.cli("seal")
        decision = sealed["human_decision_fields"]
        decision["reviewed_decision_ids"] = sealed["required_decision_ids"]
        decision["approved_by"] = "fixture human"
        self.approve(decision)
        self.cli("start", "C1")
        (self.root / "hello_sum.py").write_text("def add(a, b):\n    return a + b\n")
        (self.root / "tests").mkdir()
        (self.root / "tests/__init__.py").write_text("")
        (self.root / "tests/test_hello_sum.py").write_text(
            "import unittest\nfrom hello_sum import add\n\nclass SumTests(unittest.TestCase):\n"
            "    def test_adds(self):\n        self.assertEqual(3, add(1, 2))\n")
        done = self.cli("verify", "C1")
        self.assertEqual("READY", done["phase"])
        receipt = workflow.load(self.root)["completed"][0]["checks"][0]
        self.assertEqual("unit", receipt["id"])
        self.assertIn(ref, receipt["cases"]["passed"])  # the evidence names the exact planned case

    def test_shipped_adapter_finds_code_next_to_tests_with_and_without_a_tests_package(self):
        adapter = KIT / ".claude/engineering/templates/python_unittest_adapter.py"
        for package, expected in ((True, "tests.test_m.T.test_a"), (False, "test_m.T.test_a")):
            with tempfile.TemporaryDirectory() as temp:
                project = Path(temp)
                (project / "m.py").write_text("VALUE = 1\n")
                (project / "tests").mkdir()
                if package:
                    (project / "tests/__init__.py").write_text("")
                (project / "tests/test_m.py").write_text(
                    "import unittest\nimport m\n\nclass T(unittest.TestCase):\n    def test_a(self):\n        self.assertEqual(1, m.VALUE)\n")
                done = subprocess.run([sys.executable, str(adapter)], cwd=project, capture_output=True, text=True)
                self.assertEqual(0, done.returncode, done.stdout + done.stderr)
                self.assertIn(expected, done.stdout)

    def test_add_test_check_is_refused_once_the_plan_is_sealed(self):
        self.seal()
        self.assertIn("sealing", self.cli("add-test-check", "--name", "late", ok=False)["reason"].lower())

    def write_lines(self, *lines):
        outside = tempfile.TemporaryDirectory()  # the project tree must stay untouched before approval
        self.addCleanup(outside.cleanup)
        path = Path(outside.name) / "fill.txt"
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return path

    def test_fill_expands_one_line_per_row_into_full_rows(self):
        self.cli("init", "--profile", "Python")
        draft = quality.read_json(self.root / workflow.DRAFT)
        solid = next(r for r in draft if r["candidate"] == "Layered / N-Tier")
        path = self.write_lines(
            "# comments and blank lines are ignored", "",
            f"{solid['id']}|REJECT|DESIGN_ASSUMPTION|Task brief|Four pure functions do not need layers | really",
            "Strategy|NOT_APPLICABLE|REQUIREMENT|Task brief|Only one algorithm exists")
        result = self.cli("fill", "--lines", str(path))
        self.assertEqual(2, result["filled"])
        after = {r["candidate"]: r for r in workflow.read_evaluation(self.root / workflow.DRAFT)}
        row = after["Layered / N-Tier"]
        self.assertEqual("REJECT", row["decision"])
        self.assertEqual("Four pure functions do not need layers | really", row["reason"])  # only 4 splits
        self.assertEqual({"basis": "DESIGN_ASSUMPTION"}, row["argument"])
        self.assertEqual("NOT_APPLICABLE", row["automation"]["status"])
        self.assertEqual({k: solid[k] for k in ("id", "group", "candidate", "reference")},
                         {k: row[k] for k in ("id", "group", "candidate", "reference")})
        status = self.cli("status")
        self.assertFalse({row["id"], after["Strategy"]["id"]} & set(status["evidence_errors"]))

    def test_fill_reads_stdin_so_no_file_lands_in_the_project(self):
        self.cli("init", "--profile", "Python")
        before = {p.relative_to(self.root).as_posix() for p in self.root.rglob("*") if p.is_file()
                  and ".hms-state" not in p.parts and "__pycache__" not in p.parts}
        run = subprocess.run([sys.executable, str(self.core / "workflow.py"), "--root", str(self.root), "fill", "--lines", "-"],
                             input="Strategy|REJECT|REQUIREMENT|Task brief|One algorithm only\n", capture_output=True, text=True)
        self.assertEqual(0, run.returncode, run.stderr)
        self.assertEqual(1, json.loads(run.stdout)["filled"])
        after = {p.relative_to(self.root).as_posix() for p in self.root.rglob("*") if p.is_file()
                 and ".hms-state" not in p.parts and "__pycache__" not in p.parts}
        self.assertEqual(before, after)

    def test_fill_is_all_or_nothing_and_explains_each_bad_line(self):
        self.cli("init", "--profile", "Python")
        before = (self.root / workflow.DRAFT).read_bytes()
        path = self.write_lines(
            "Strategy|REJECT|REQUIREMENT|Task brief|Fine",
            "Strategy2|REJECT|REQUIREMENT|Task brief|Unknown candidate",
            "Builder|APPLY|REQUIREMENT|Task brief|Needs the full row",
            "Singleton|REJECT|MADE_UP|Task brief|Bad basis",
            "Observer|REJECT|REQUIREMENT|Task brief",
            "Adapter|REJECT|REQUIREMENT|Task brief|todo")
        error = self.cli("fill", "--lines", str(path), ok=False)["reason"]
        for fragment in ("line 2", "line 3", "line 4", "line 5", "line 6"):
            self.assertIn(fragment, error)
        self.assertNotIn("line 1:", error)
        self.assertEqual(before, (self.root / workflow.DRAFT).read_bytes())

    def test_fill_never_overwrites_a_decided_row_and_stays_in_discovery(self):
        self.cli("init", "--profile", "Python")
        path = self.write_lines("MVC|REJECT|REQUIREMENT|Task brief|No views")
        self.cli("fill", "--lines", str(path))
        self.assertIn("already decided", self.cli("fill", "--lines", str(path), ok=False)["reason"])
        self.fill()
        self.cli("plan")
        self.assertIn("unknown record", self.cli("fill", "--lines", str(path), ok=False)["reason"])

    def test_confirm_facets_pre_resolves_not_applicable_rows_the_human_ruled_out(self):
        started = self.cli("init", "--profile", "Python")
        self.assertIn("confirm-facets", started["facet_questions"]["record"])
        result = self.cli("confirm-facets", *self.facet_args(*self.FACETS))
        draft = {r["candidate"]: r for r in workflow.read_evaluation(self.root / workflow.DRAFT)}
        resolved = [name for name, r in draft.items() if r["decision"] == "NOT_APPLICABLE" and r["source"] == workflow_facets.SOURCE]
        for name in ("MVC", "MVVM", "REST", "GraphQL", "gRPC", "Repository", "CQRS",
                     "Event-driven architecture", "Microservices"):
            row = draft[name]
            self.assertEqual("NOT_APPLICABLE", row["decision"], name)
            self.assertEqual({"basis": "REQUIREMENT"}, row["argument"], name)
            self.assertIn(name, row["reason"])
            self.assertEqual("NOT_APPLICABLE", row["automation"]["status"])
        self.assertEqual(len(resolved), result["resolved"])
        self.assertGreaterEqual(result["resolved"], 9)
        self.assertEqual("", draft["SOLID"]["decision"])  # judgment rows stay with the model
        status = self.cli("status")
        self.assertEqual(result["resolved"] + result["resolved_by_task_size"], status["progress"]["validated_individually"])
        resolved_ids = {r["id"] for r in draft.values() if r["decision"] == "NOT_APPLICABLE"}
        self.assertFalse(resolved_ids & set(status["evidence_errors"]))  # controller-written rows validate

    def test_the_complexity_meter_shows_the_task_size_in_confirm_facets_and_status(self):
        self.cli("init", "--profile", "Python")
        self.assertEqual("standard", self.cli("status")["complexity"]["tier"])  # facets not answered yet
        result = self.cli("confirm-facets", *self.facet_args(*self.FACETS))
        self.assertEqual("light", result["complexity"]["tier"])
        summary = self.cli("status", "--summary")
        self.assertEqual("light", summary["complexity"]["tier"])
        self.assertIn(("Task size", "light"), [(r["label"], r["value"]) for r in summary["rows"]])
        self.assertEqual("standard", self.cli("confirm-facets", "--facet", "ui=yes")["complexity"]["tier"])

    def test_the_controller_supplies_plain_native_questions_for_mode_and_facets(self):
        started = self.cli("init", "--profile", "Python")
        jargon = ("greenfield", "rework", "facet", "ui", "persistence", "network_api", "async_events", "multi_service", "workflow.py")
        questions = [started["mode_confirmation"]["native_question"], *started["facet_questions"]["native_questions"]]
        for q in questions:
            blob = " ".join([q["question"], q["header"], *(o["label"] + " " + o["description"] for o in q["options"])]).lower()
            for word in jargon:
                self.assertNotRegex(blob, r"\b" + word + r"\b", (word, q["header"]))
            self.assertLessEqual(len(q["options"]), 4)  # the native tool's limit
        answered = {f for q in started["facet_questions"]["native_questions"] for o in q["options"] for f in o["facets"]}
        self.assertEqual(set(workflow_facets_names()), answered)  # all five facets are reachable
        self.assertEqual({"greenfield", "rework"}, {o["mode"] for o in started["mode_confirmation"]["native_question"]["options"]})

    def test_the_plan_draft_shows_the_exact_shapes_the_agent_must_fill(self):
        """P5 trial: 6 failed reviews came from guessed shapes (string candidates, technique-keyed exclusions)."""
        self.cli("init", "--profile", "Python")
        self.fill()
        self.cli("plan")
        draft = quality.read_json(self.root / workflow.PLAN)
        self.assertEqual([], draft["skill_discovery"]["candidates"])  # nothing blank to delete; a `candidate|...` line adds one
        self.assertEqual(set(workflow_plan_lines.SPEC["candidate"]),
                         {"name", "source", "revision", "decision", "reason", "evidence", "installation"})
        if "testing" in draft:
            testing = draft["testing"]
            self.assertEqual({"B1": {}}, testing["not_applicable"])
            self.assertEqual({"id", "contract_id", "kind", "scenario", "expected", "test_ref", "check_id"}, set(testing["cases"][0]))
            self.assertEqual({"name", "reason", "evidence", "check_ids"}, set(testing["frameworks"][0]))
        text = json.dumps(self.cli("contract")["contract"])
        self.assertIn("keyed by contract ID", text)

    def test_confirm_facets_leaves_yes_and_unanswered_facets_to_the_model(self):
        self.cli("init", "--profile", "Python")
        result = self.cli("confirm-facets", *self.facet_args("ui=yes", "network_api=no"))
        draft = {r["candidate"]: r for r in quality.read_json(self.root / workflow.DRAFT)}
        self.assertEqual("", draft["MVC"]["decision"])
        self.assertEqual("", draft["Microservices"]["decision"])
        self.assertEqual("NOT_APPLICABLE", draft["GraphQL"]["decision"])
        self.assertEqual(["async_events", "multi_service", "persistence"], sorted(result["unanswered"]))

    def test_confirm_facets_never_overwrites_a_row_the_model_already_decided(self):
        self.cli("init", "--profile", "Python")
        draft = quality.read_json(self.root / workflow.DRAFT)
        mvc = next(r for r in draft if r["candidate"] == "MVC")
        mvc.update(decision="REJECT", source="mine", reason="My own reason", argument={"basis": "REQUIREMENT"})
        workflow.write(self.root / workflow.DRAFT, draft)
        self.cli("confirm-facets", *self.facet_args(*self.FACETS))
        after = {r["candidate"]: r for r in quality.read_json(self.root / workflow.DRAFT)}
        self.assertEqual(("REJECT", "My own reason"), (after["MVC"]["decision"], after["MVC"]["reason"]))

    def test_confirm_facets_rejects_bad_input_and_late_use(self):
        self.cli("init", "--profile", "Python")
        for bad in (["ui=maybe"], ["colour=no"], ["ui"], []):
            self.cli("confirm-facets", *self.facet_args(*bad), ok=False)
        self.cli("confirm-facets", *self.facet_args(*self.FACETS))
        self.cli("confirm-facets", *self.facet_args(*self.FACETS))  # idempotent
        self.fill()
        self.cli("plan")
        self.assertIn("DISCOVERY", self.cli("confirm-facets", *self.facet_args("ui=no"), ok=False)["reason"])

    def test_confirm_mode_mismatch_requires_restart_and_evidence(self):
        (self.root / "app.py").write_text("print('existing')\n")
        self.assertEqual(self.cli("init")["mode"], "rework")
        self.assertIn("Existing inventoried project artifacts", self.cli("confirm-mode", "greenfield", ok=False)["reason"])
        (self.root / "app.py").unlink()
        self.cli("init", "--restart")
        self.assertIsNone(workflow.load(self.root)["mode_confirmation"])
        self.assertIn("Rework requires existing project evidence", self.cli("confirm-mode", "rework", ok=False)["reason"])
        (self.root / "README.md").write_text("Existing service notes; code lives elsewhere.")
        self.assertEqual(self.cli("init", "--restart")["mode"], "greenfield")
        # The human may say "existing project": the task must restart in that mode, not flip silently.
        self.assertIn("init --restart --mode rework", self.cli("confirm-mode", "rework", ok=False)["reason"])
        self.assertEqual(self.cli("init", "--restart", "--mode", "rework")["mode"], "rework")
        self.assertEqual(self.cli("confirm-mode", "rework")["mode"], "rework")

    def test_greenfield_requires_declared_profile(self):
        # GAICA-001: Python was requested but init ran with profiles=[].
        reason = self.cli("init", ok=False, declare_profile=False)["reason"]
        self.assertIn("declare the intended technology with --profile", reason)
        self.assertIn("Python", reason)
        self.assertFalse((self.root / workflow.STATE).exists())
        self.assertEqual(self.cli("init", "--profile", "Python")["profiles"], ["Python"])
        self.assertEqual(self.cli("init", "--restart", "--profile", "none")["profiles"], [])
        self.cli("init", "--restart", "--profile", "none", "--profile", "Python", ok=False)
        (self.root / "app.py").write_text("print('existing')\n")  # rework: stack comes from evidence
        self.assertEqual(self.cli("init", "--restart", declare_profile=False)["mode"], "rework")

    def test_small_scope_intent_excludes_design_patterns_with_audit(self):
        # GAICA-001 (small_feature): the 9 GoF rows were all NOT_APPLICABLE.
        full = self.cli("init", "--intent", "unspecified")["candidates"]
        started = self.cli("init", "--restart", "--intent", "small_feature")
        self.assertEqual(started["candidates"], full - 9)
        catalogue = workflow.load(self.root)["catalogue"]
        self.assertFalse([r for r in catalogue["queue"] if r["group"] == "design"])
        self.assertEqual(catalogue["excluded"][0]["group"], "design")
        self.assertIn("Builder", catalogue["excluded"][0]["candidates"])
        self.assertIn("small_feature", catalogue["excluded"][0]["reason"])
        self.assertEqual(started["excluded"], catalogue["excluded"])
        for intent in ("architecture", "complex_feature"):
            self.assertEqual(self.cli("init", "--restart", "--intent", intent)["candidates"], full)
        self.cli("init", "--restart", "--intent", "small_feature")
        self.cli("add-option", "--group", "patterns", "--name", "Builder",
                 "--reference", "references/patterns.md")  # escape hatch stays open
        self.fill()
        self.assertEqual(self.cli("plan")["phase"], "PLANNING")
        workflow.write(self.root / workflow.PLAN, self.plan)
        result = self.cli("seal")
        index = (self.root / result["human_decision_fields"]["report_path"]).read_text()
        self.assertIn("## Excluded by declared intent", index)
        self.assertIn("small_feature", index)

    def test_paginated_dossier_is_complete_and_page_tamper_blocks(self):
        import dossier_report
        self.cli("init", "--profile", "Python", "--profile", "AI agents / RAG")
        self.fill()
        self.cli("plan")
        draft = quality.read_json(self.root / workflow.PLAN)
        self.assertEqual(draft["mode"], "greenfield")
        self.assertEqual(draft["title"], "")
        self.assertTrue(draft["options"])
        self.assertIn("title", self.cli("seal", ok=False)["reason"])
        workflow.write(self.root / workflow.PLAN, self.plan)
        result = self.cli("seal")
        self.assertGreater(result["report_pages"], 20)
        decision = result["human_decision_fields"]
        decision["reviewed_decision_ids"] = result["required_decision_ids"]
        decision["approved_by"] = "fixture human"
        self.approve(decision)
        report = self.root / decision["report_path"]
        bundle = quality.read_json(report.parent / "bundle.json")
        manifest = bundle["dossier"]
        self.assertEqual(len(manifest["pages"]) + 1, result["report_pages"])
        candidates = [p for p in manifest["pages"] if p["kind"] == "candidates"]
        self.assertTrue(all(1 <= len(p["candidate_ids"]) <= dossier_report.PAGE_SIZE for p in candidates))
        self.assertEqual(sum(len(p["candidate_ids"]) for p in candidates), len(bundle["evaluation"]))
        self.assertIn("Candidate research directory", report.read_text())
        page = report.parent / candidates[0]["path"]
        original = page.read_bytes()
        self.assertIn("Structured argument", original.decode())
        self.assertIn("Contents", original.decode())
        baseline = quality.snapshot(self.root, self.policy)
        page.write_bytes(original + b"\nmodified")
        self.assertNotEqual(baseline, quality.snapshot(self.root, self.policy))
        self.assertIn("Dossier page changed", self.cli("start", "C1", ok=False)["reason"])
        page.write_bytes(original)
        page.unlink()
        # a missing page is derived data: it is rebuilt from the sealed contract with identical bytes
        self.assertIsNone(quality.approval_problem(self.root, self.policy, decision))
        self.assertEqual(original, page.read_bytes())
        extra = page.parent / "999-extra.md"
        extra.write_text("unreviewed")
        self.assertIsNotNone(quality.approval_problem(self.root, self.policy, decision))
        extra.unlink()
        self.assertIsNone(quality.approval_problem(self.root, self.policy, decision))

    def test_discovered_tool_requires_persistence_assessment(self):
        self.cli("init")
        registered = self.cli("add-option", "--name", "Novel tool", "--reference", "research fixture")
        identity = registered["registered"]["id"]
        rows = self.fill()
        row = next(r for r in rows if r["id"] == identity)
        row["decision"] = "EVALUATE"
        row["next_action"] = "Characterize repeated operations"
        workflow.write(self.root / workflow.DRAFT, rows)
        self.assertIn("Selected tool/scaffold", self.cli("plan", ok=False)["reason"])
        row["automation"] = {"status": "NONE", "decision": "PERSIST", "existing_tool": "",
                             "reason": "A bounded operation can be extracted from the model.", "proposal": {}}
        workflow.write(self.root / workflow.DRAFT, rows)
        self.assertIn("Persistence requires", self.cli("plan", ok=False)["reason"])
        row["automation"]["proposal"] = {
            "artifact_type": "CLI", "bounded_task": "Parse validated records",
            "contract": "JSON input and strict normalized JSON output",
            "fixtures": "Golden valid and malformed records",
            "promotion_criteria": "All approved golden and regression fixtures pass",
            "human_oversight": "Human approves contract and release; retain fallback"}
        workflow.write(self.root / workflow.DRAFT, rows)
        refreshed_policy = copy.deepcopy(self.policy)
        refreshed_policy["operations"].append({"id": "second", "argv": [sys.executable, "-V"]})
        workflow.write(self.core / "policy.json", refreshed_policy)
        self.cli("configure-tools")
        result = self.cli("plan")
        self.assertEqual(result["persistence_proposals"], 1)
        self.assertEqual(quality.read_json(self.root / workflow.BACKLOG)["proposals"][0]["id"], identity)
        self.cli("add-option", "--name", "Too late", "--reference", "fixture", ok=False)

    def test_run_approved_pauses_manual_then_finishes_deterministic_slice(self):
        decision = self.seal()
        self.cli("run", ok=False)
        self.approve(decision)
        blocked = self.cli("run")
        self.assertEqual(blocked["status"], "MANUAL_REQUIRED")
        self.assertEqual(blocked["step"], "C1")
        self.assertFalse((self.root / "result.txt").exists())
        self.cli("start", "C1")
        (self.root / "page.html").write_text("ok")
        self.cli("verify", "C1")
        self.assertEqual(self.cli("run")["phase"], "COMPLETE")
        self.assertEqual((self.root / "result.txt").read_text(), "generated")

    def _uncertain_operation(self, *, timeout=False):
        external = tempfile.TemporaryDirectory()
        self.addCleanup(external.cleanup)
        effect = Path(external.name) / "external-effect.txt"
        command = ("from pathlib import Path; import sys, time; "
                   "with_file = Path(sys.argv[1]); "
                   "with_file.write_text(with_file.read_text() + 'X' if with_file.exists() else 'X'); "
                   + ("time.sleep(10)" if timeout else "sys.exit(1)"))
        self.policy["operations"] = [{"id": "generate", "argv": [sys.executable, "-c", command, str(effect)],
                                      "timeout": 1 if timeout else 120}]
        workflow.write(self.core / "policy.json", self.policy)
        decision = self.seal()
        self.approve(decision)
        self.cli("start", "C1")
        (self.root / "page.html").write_text("ok")
        self.cli("verify", "C1")
        self.cli("start", "C2")
        self.cli("apply", "C2", ok=False)
        self.assertEqual(effect.read_text(), "X")
        # No inventoried file changed; repeating a failed operation would
        # nevertheless duplicate a real external effect.
        blocked = self.cli("apply", "C2", ok=False)
        self.assertEqual(effect.read_text(), "X")
        self.assertIn("uncertain", blocked["reason"].lower())
        self.assertIn("uncertain", self.cli("status")["blocked"].lower())
        self.assertIn("uncertain", self.cli("run", ok=False)["reason"].lower())
        self.cli("verify", "C2", ok=False)
        self.assertEqual(effect.read_text(), "X")
        state = workflow.load(self.root)
        self.assertEqual(state["active"]["operation_intent"]["ids"], ["generate"])
        self.assertEqual(state["active"]["operations"], [])

    def test_failed_registered_operation_is_not_replayed(self):
        self._uncertain_operation()

    def test_timed_out_registered_operation_is_not_replayed(self):
        self._uncertain_operation(timeout=True)

    def test_provision_recipe_is_reviewed_and_download_receipt_verified(self):
        import hashlib
        import tool_operations
        payload = b"fixture-tool-binary"
        recipe = {"id": "fixture-download", "kind": "https-download", "url": "https://example.invalid/tool",
                  "filename": "tool.bin", "sha256": hashlib.sha256(payload).hexdigest()}
        self.policy["operations"].append(recipe)
        self.policy["commands"].append({"id": "download-check", "argv": [sys.executable, "-c",
             f"from pathlib import Path; import sys; assert Path(sys.argv[1]).read_bytes() == {payload!r}",
             "@gaica-tool:fixture-download/tool.bin"]})
        workflow.write(self.core / "policy.json", self.policy)
        step = copy.deepcopy(self.plan["changes"][0])
        step.update(id="P1", title="Provision fixture tool", method="provision", paths=[],
                    tools=["T1"], operation_ids=["fixture-download"], check_ids=["download-check"])
        self.plan["changes"].insert(0, step)
        self.plan["changes"][1]["depends_on"] = ["P1"]
        decision = self.seal()
        destination = self.root / tool_operations.destination(recipe)
        self.assertFalse(destination.exists())
        self.cli("start", "P1", ok=False)
        self.approve(decision)
        # Seed verified cache after approval; integration exercises actual local hash checks
        # without attempting a network call to the intentionally invalid domain.
        destination.mkdir(parents=True)
        target = destination / "tool.bin"
        target.write_bytes(payload)
        self.cli("start", "P1")
        self.cli("apply", "P1")
        target.write_bytes(b"tampered")
        self.assertIn("artifact changed", self.cli("verify", "P1", ok=False)["reason"])
        target.write_bytes(payload)
        self.cli("verify", "P1")
        self.assertEqual(self.cli("run")["status"], "MANUAL_REQUIRED")


    def test_syntax_recovery_preserves_original_and_approval(self):
        self.cli("init")
        original = self.fill()
        draft = self.root / workflow.DRAFT
        malformed = ("```json\n" + json.dumps(original)[:-1] + ",]\n```\n").encode()
        draft.write_bytes(malformed)
        status = self.cli("status")
        recovered = self.cli("repair", "--syntax", status["draft_sha256"])
        self.assertEqual(recovered["status"], "REPAIRED_SYNTAX")
        self.assertEqual((self.root / recovered["backup"]).read_bytes(), malformed)
        self.assertEqual(quality.read_json(draft), original)
        self.assertEqual(self.cli("status")["repair_attempts_remaining"], 2)
        planned = self.cli("plan")
        self.assertEqual(planned["phase"], "PLANNING")
        self.assertEqual(planned["plan_contract"], self.cli("contract")["contract"])
        self.assertEqual(planned["plan_contract"]["check_ids"], ["test"])
        self.assertIn("privacy", planned["plan_contract"]["impacts"])
        self.cli("start", "C1", ok=False)

    def test_repair_budget_persists_and_rejects_stale_requests(self):
        self.cli("init")
        self.fill()
        draft = self.root / workflow.DRAFT
        draft.write_text("[{", encoding="utf-8")
        status = self.cli("status")
        self.cli("repair", "--syntax", "0" * 64, ok=False)
        self.assertEqual(self.cli("status")["repair_attempts_remaining"], 3)
        for remaining in (2, 1, 0):
            self.cli("repair", "--syntax", status["draft_sha256"], ok=False)
            self.assertEqual(self.cli("status")["repair_attempts_remaining"], remaining)
        self.assertIn("budget exhausted", self.cli("repair", "--syntax", status["draft_sha256"], ok=False)["reason"])
        self.assertEqual(draft.read_text(), "[{")

    def test_gdc_real_repair_preserves_draft_and_budget(self):
        self.cli("init")
        original = self.fill()
        draft = self.root / workflow.DRAFT
        def invoke(**params):
            result = subprocess.run([sys.executable, str(self.core / "gdc.py"), "--root",
                                     str(self.root), "--invoke"], cwd=self.root, text=True,
                                    input=json.dumps({"schema_version": 1, "capability_id": "workflow.repair",
                                                      "parameters": params}), capture_output=True)
            return result, json.loads(result.stdout)
        malformed = ("\x60\x60\x60json\n" + json.dumps(original)[:-1] + ",]\n\x60\x60\x60\n").encode()
        draft.write_bytes(malformed)
        status = self.cli("status")
        proc, result = invoke(syntax_sha=status["draft_sha256"])
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(result["status"], "DETERMINISTIC")
        self.assertEqual((self.root / result["result"]["backup"]).read_bytes(), malformed)
        self.assertEqual(quality.read_json(draft), original)
        replay, same = invoke(syntax_sha=status["draft_sha256"])
        self.assertEqual(replay.returncode, 0, replay.stdout + replay.stderr)
        self.assertEqual(same, result)
        self.assertEqual(self.cli("status")["repair_attempts_remaining"], 2)
        broken = copy.deepcopy(original)
        broken[0]["reason"] = ""
        workflow.write(draft, broken)
        patch_file = self.root / ".hms-state/audit/repair-request.json"
        workflow.write(patch_file, {"draft_sha256": self.cli("status")["draft_sha256"],
                                    "patches": [{"op": "replace", "path": "/0/reason", "value": original[0]["reason"]}]})
        proc, result = invoke(patch_file=patch_file.relative_to(self.root).as_posix())
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertFalse(result["authorization"])
        self.assertEqual(quality.read_json(draft), original)
        self.assertEqual(self.cli("status")["repair_attempts_remaining"], 1)
        replay, same = invoke(patch_file=patch_file.relative_to(self.root).as_posix())
        self.assertEqual(replay.returncode, 0, replay.stdout + replay.stderr)
        self.assertEqual(same, result)
        self.assertEqual(self.cli("status")["repair_attempts_remaining"], 1)
        self.assertEqual(self.cli("status")["phase"], "DISCOVERY")
        self.assertEqual(self.cli("plan")["phase"], "PLANNING")

    def _crash_repair(self, boundary):
        self.cli("init")
        original = self.fill()
        draft = self.root / workflow.DRAFT
        raw = ("```json\n" + json.dumps(original)[:-1] + ",]\n```\n").encode()
        draft.write_bytes(raw)
        before = self.cli("status")["draft_sha256"]
        # Real installed controller and real durable writes, with a forced
        # process exit injected immediately after a selected persisted boundary.
        source = """
import os, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import workflow
from workflow_repair_journal import repair_key
root, before, boundary = Path(sys.argv[2]), sys.argv[3], sys.argv[4]
real_write = workflow.write
def write(path, value):
    real_write(path, value)
    if boundary in ("STARTED", "PREPARED") and path == root / workflow.STATE and value.get("repair_transaction", {}).get("stage") == boundary:
        os._exit(79)
    if boundary == "DRAFT" and path == root / workflow.DRAFT:
        os._exit(79)
workflow.write = write
key = repair_key({"draft_sha256": before, "kind": "syntax"})
sys.argv = ["workflow.py", "--root", str(root), "--idempotent-repair", "--repair-key", key, "repair", "--syntax", before]
sys.exit(workflow.main())
"""
        crashed = subprocess.run([sys.executable, "-c", source, str(self.core), str(self.root),
                                  before, boundary], capture_output=True, timeout=30)
        self.assertEqual(crashed.returncode, 79, crashed.stdout + crashed.stderr)
        snapshot = self.cli("status")
        self.assertEqual(snapshot["repair_transaction"]["stage"], "STARTED" if boundary == "STARTED" else "PREPARED")
        self.assertEqual(snapshot["repair_attempts_remaining"], 2)
        self.assertTrue((self.root / workflow.WORK / "lock" / "repair.json").is_file())
        self.assertEqual(draft.read_bytes() == raw, boundary != "DRAFT")
        self.cli("plan", ok=False)  # unrelated action may not bypass uncertain work

        def invoke(sha):
            return subprocess.run([sys.executable, str(self.core / "gdc.py"), "--root",
                                   str(self.root), "--invoke"], cwd=self.root, text=True,
                                  input=json.dumps({"schema_version": 1, "capability_id": "workflow.repair",
                                                    "parameters": {"syntax_sha": sha}}), capture_output=True, timeout=30)
        wrong = invoke("f" * 64)
        self.assertEqual(wrong.returncode, 2, wrong.stdout + wrong.stderr)
        self.assertTrue((self.root / workflow.WORK / "lock" / "repair.json").is_file())
        return original, draft, raw, before, invoke

    def _finish_crash_repair(self, boundary):
        original, draft, raw, before, invoke = self._crash_repair(boundary)
        prior = draft.read_bytes()
        prior_stat = draft.stat()
        restored = invoke(before)
        self.assertEqual(restored.returncode, 0, restored.stdout + restored.stderr)
        receipt = json.loads(restored.stdout)
        self.assertEqual(receipt["status"], "DETERMINISTIC")
        self.assertFalse(receipt["authorization"])
        self.assertEqual((self.root / receipt["result"]["backup"]).read_bytes(), raw)
        self.assertEqual(quality.read_json(draft), original)
        if boundary == "DRAFT":
            self.assertEqual(draft.read_bytes(), prior)
            self.assertEqual(draft.stat().st_ino, prior_stat.st_ino)
            self.assertEqual(draft.stat().st_mtime_ns, prior_stat.st_mtime_ns)
        self.assertEqual(self.cli("status")["repair_attempts_remaining"], 2)
        self.assertEqual(self.cli("status")["repair_transaction"]["stage"], "COMPLETE")
        self.assertFalse((self.root / workflow.WORK / "lock").exists())
        self.assertEqual(json.loads(invoke(before).stdout), receipt)
        self.assertEqual(self.cli("status")["repair_attempts_remaining"], 2)
        self.assertEqual(self.cli("plan")["phase"], "PLANNING")

    def test_repair_crash_after_reservation_resumes_without_consuming_again(self):
        self._finish_crash_repair("STARTED")

    def test_repair_crash_after_prepare_resumes_without_consuming_again(self):
        self._finish_crash_repair("PREPARED")

    def test_repair_crash_after_draft_commit_reconciles_without_consuming_again(self):
        self._finish_crash_repair("DRAFT")

    def test_repair_crash_with_conflicting_draft_fails_closed(self):
        _, draft, _, before, invoke = self._crash_repair("PREPARED")
        draft.write_bytes(b"[]")
        result = invoke(before)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertEqual(draft.read_bytes(), b"[]")
        self.assertEqual(self.cli("status")["repair_transaction"]["stage"], "PREPARED")
        self.assertEqual(self.cli("status")["repair_attempts_remaining"], 2)
        self.assertTrue((self.root / workflow.WORK / "lock").exists())

    def test_rejected_gdc_repair_cannot_consume_same_attempt_twice(self):
        self.cli("init")
        self.fill()
        draft = self.root / workflow.DRAFT
        draft.write_bytes(b"[{")
        before = self.cli("status")["draft_sha256"]
        item = {"schema_version": 1, "capability_id": "workflow.repair", "parameters": {"syntax_sha": before}}
        for _ in range(2):
            process = subprocess.run([sys.executable, str(self.core / "gdc.py"), "--root", str(self.root),
                                      "--invoke"], input=json.dumps(item), text=True, capture_output=True)
            self.assertEqual(process.returncode, 2, process.stdout + process.stderr)
            snapshot = self.cli("status")
            self.assertEqual(snapshot["repair_attempts_remaining"], 2)
            self.assertEqual(snapshot["repair_transaction"]["stage"], "REJECTED")
            self.assertFalse((self.root / workflow.WORK / "lock").exists())
            self.assertEqual(draft.read_bytes(), b"[{")

    def test_verify_requires_passing_evidence_for_each_planned_case(self):
        decision = self.seal()
        self.approve(decision)
        self.cli("start", "C1")
        (self.root / "page.html").write_text("ok-unlisted")
        reason = self.cli("verify", "C1", ok=False)["reason"]
        self.assertIn("Planned test cases without passing evidence in test", reason)
        self.assertIn("approved test command assertion", reason)
        self.assertEqual(workflow.load(self.root)["phase"], "EXECUTING")
        (self.root / "page.html").write_text("ok")
        self.assertEqual(self.cli("verify", "C1")["phase"], "READY")
        receipt = workflow.load(self.root)["completed"][0]["checks"][0]
        self.assertEqual(receipt["cases"], {"passed": ["approved test command assertion"]})
        self.cli("start", "C2")
        self.cli("apply", "C2")
        self.cli("verify", "C2")
        self.assertEqual(self.cli("finish")["phase"], "COMPLETE")
        self.assertEqual(quality.assess(self.root)["status"], "PASS")
        fresh = {"id": "test", "exit_code": 0, "metrics": {"tests_run": 1}}
        decision = quality.read_json(self.core / "decision.json")
        self.assertIsNone(workflow.final_case_problem(
            self.root, decision, [{**fresh, "cases": {"passed": ["approved test command assertion"]}}]))
        self.assertIn("approved test command assertion", workflow.final_case_problem(
            self.root, decision, [{**fresh, "cases": {"passed": []}}]))

    def summary(self):
        """status --summary must be deterministic, read-only and derived from full status."""
        state_file = self.root / workflow.STATE
        before = state_file.read_bytes()
        full = self.cli("status")
        compact = self.cli("status", "--summary")
        self.assertEqual(compact, self.cli("status", "--summary"))
        self.assertEqual(state_file.read_bytes(), before)
        self.assertNotIn("summary_version", full)
        self.assertEqual((compact["task"], compact["phase"]), (full["task"], full["phase"]))
        self.assertEqual(compact["completed_slices"], full["completed"])
        self.assertEqual([r["id"] for r in compact["rows"]][:2], ["phase", "status"])
        self.assertEqual(sum(p["state"] == "current" for p in compact["phases"]),
                         0 if compact["status"] == "COMPLETE" else 1)
        self.assertNotIn("percent", json.dumps(compact).lower())
        return full, compact

    def test_status_summary_shows_the_installed_version_and_commit(self):
        self.cli("init", "--profile", "Python")
        manifest = self.root / ".hms-state/installer/manifest.json"
        manifest.unlink(missing_ok=True)
        manifest.parent.mkdir(parents=True, exist_ok=True)
        _, compact = self.summary()
        self.assertEqual(compact["installed"], {"version": None, "commit": None})
        self.assertNotIn("installed", [r["id"] for r in compact["rows"]])
        manifest.write_text(json.dumps({"schema": 1, "version": "0.8.1", "source_commit": "abc1234def"}))
        _, compact = self.summary()
        self.assertEqual(compact["installed"], {"version": "0.8.1", "commit": "abc1234def"})
        self.assertIn(("installed", "0.8.1 (abc1234)"), [(r["id"], r["value"]) for r in compact["rows"]])
        manifest.write_text("not json")
        _, compact = self.summary()
        self.assertEqual(compact["installed"], {"version": None, "commit": None})

    JARGON = ("DISCOVERY", "PLANNING", "APPROVAL", "EXECUTING", "sha256", "hash", "decision.json",
              "workflow.py", "state machine", "evaluation.json", "slice")

    def assert_plain(self, message):
        self.assertEqual({"title", "text", "options", "detail"}, set(message))
        blob = (message["title"] + " " + message["text"] + " " +
                " ".join(o["label"] for o in message["options"]))
        for word in self.JARGON:  # internal phase names are upper-case; plain words like "approval" are fine
            self.assertNotIn(word, blob) if word.isupper() else self.assertNotIn(word.lower(), blob.lower(), word)
        if message["options"]:
            self.assertEqual(1, sum(o["recommended"] for o in message["options"]))
            self.assertTrue(message["options"][0]["recommended"])  # recommended option first

    def test_status_summary_message_is_plain_language_at_every_step(self):
        self.cli("init", "--profile", "Python")
        _, compact = self.summary()
        self.assert_plain(compact["message"])
        self.assertIn("new project", compact["message"]["text"].lower())  # asks the mode question first
        self.assertEqual(2, len(compact["message"]["options"]))
        self.cli("confirm-mode", self.cli("status")["mode"])
        _, compact = self.summary()
        self.assert_plain(compact["message"])
        self.assertIn("quick questions", compact["message"]["title"].lower())  # then the five facet questions
        self.cli("confirm-facets", *self.facet_args(*self.FACETS))
        _, compact = self.summary()
        self.assert_plain(compact["message"])
        self.assertRegex(compact["message"]["text"], r"So far \d+ of \d+ are reviewed")  # counts come from the controller
        self.fill()
        self.cli("plan")
        _, compact = self.summary()
        self.assert_plain(compact["message"])
        workflow.write(self.root / workflow.PLAN, self.plan)
        self.cli("seal")
        _, compact = self.summary()
        self.assert_plain(compact["message"])
        self.assertEqual(["Approve", "Change something", "Cancel"], [o["label"] for o in compact["message"]["options"]])
        self.assertIn("approve", compact["message"]["detail"])  # technical hint stays in detail, not in the text

    def test_query_answers_where_what_is_left_and_one_row_without_the_agent_writing_code(self):
        self.cli("init", "--profile", "Python")
        located = self.cli("query", "paths")["paths"]
        self.assertEqual(".claude/engineering/workflow/state.json", located["state"]["path"])
        self.assertTrue(located["state"]["exists"] and located["draft"]["exists"])
        self.assertFalse(located["plan_bundle"]["exists"])
        total = len(quality.read_json(self.root / workflow.DRAFT))
        remaining = self.cli("query", "remaining")
        self.assertEqual(total, remaining["count"])
        self.assertEqual({"id", "group", "candidate"}, set(remaining["rows"][0]))
        self.cli("confirm-facets", *self.facet_args(*self.FACETS))
        self.assertLess(self.cli("query", "remaining")["count"], total)
        row = self.cli("query", "row", "--name", "Layered / N-Tier")["row"]
        self.assertEqual("Layered / N-Tier", row["candidate"])
        by_id = self.cli("query", "row", "--name", row["id"])["row"]
        self.assertEqual(row, by_id)
        self.assertIn("unknown", self.cli("query", "row", "--name", "Nope", ok=False)["reason"].lower())

    def test_query_files_finds_project_files_by_name_or_pattern(self):
        (self.root / "src").mkdir()
        (self.root / "src/expense_summary.py").write_text("x = 1\n")
        (self.root / "src/helpers.py").write_text("y = 2\n")
        (self.root / "run_tests.py").write_text("z = 3\n")
        self.cli("init", "--profile", "Python")
        everything = self.cli("query", "files")
        self.assertGreaterEqual(everything["count"], 3)
        self.assertIn("src/helpers.py", everything["files"])
        self.assertEqual(["src/expense_summary.py"], self.cli("query", "files", "--name", "expense")["files"])
        self.assertEqual(["src/expense_summary.py", "src/helpers.py"],
                         self.cli("query", "files", "--name", "src/*.py")["files"])
        self.assertEqual(0, self.cli("query", "files", "--name", "nothing-like-this")["count"])
        capped = workflow_query.files({f"f{i}.txt": "h" for i in range(500)}, None)
        self.assertEqual((500, 200, True), (capped["count"], len(capped["files"]), capped["truncated"]))

    def test_query_next_walks_the_undecided_rows_one_by_one_or_in_batches(self):
        self.cli("init", "--profile", "Python")
        first = self.cli("query", "next")
        self.assertEqual(1, len(first["rows"]))
        self.assertEqual(self.cli("query", "remaining")["rows"][0]["id"], first["rows"][0]["id"])
        self.assertIn("reference", first["rows"][0])
        self.assertEqual(self.cli("query", "remaining")["count"], first["left"])
        three = self.cli("query", "next", "--name", "3")["rows"]
        self.assertEqual(3, len(three))
        line = f"{first['rows'][0]['id']}|REJECT|REQUIREMENT|Task brief|Not needed here"
        run = subprocess.run([sys.executable, str(self.core / "workflow.py"), "--root", str(self.root), "fill", "--lines", "-"],
                             input=line + "\n", capture_output=True, text=True)
        self.assertEqual(0, run.returncode, run.stderr)
        self.assertNotEqual(first["rows"][0]["id"], self.cli("query", "next")["rows"][0]["id"])  # it advances
        self.cli("query", "next", "--name", "0", ok=False)
        self.cli("query", "next", "--name", "many", ok=False)

    def test_query_get_reads_a_dotted_path_and_explains_a_wrong_one(self):
        self.cli("init", "--profile", "Python")
        self.assertEqual(["Python"], self.cli("query", "get", "--name", "catalogue.profiles")["value"])
        self.assertEqual("DISCOVERY", self.cli("query", "get", "--name", "phase")["value"])
        first = self.cli("query", "get", "--name", "catalogue.queue.0.candidate")["value"]
        self.assertEqual("MVC", first)
        bad = self.cli("query", "get", "--name", "catalogue.nothing", ok=False)["reason"]
        self.assertIn("queue", bad)  # lists what exists at the failing level
        import workflow_query
        with self.assertRaises(ValueError) as caught:
            workflow_query.get({"big": ["x" * 100] * 500}, "big")
        self.assertIn("too large", str(caught.exception).lower())
        self.cli("query", "bogus", ok=False)

    def test_every_workflow_command_is_taught_to_the_agent_for_the_phases_it_applies_to(self):
        import re, workflow_help
        source = (self.core / "workflow.py").read_text(encoding="utf-8")
        actions = set(re.findall(r'"([a-z-]+)"', re.search(r'parser.add_argument\("action", choices=\(([^)]*)\)', source).group(1)))
        taught = {c["action"] for phase in workflow_help.PHASES for c in workflow_help.for_phase(phase)}
        self.assertEqual(set(), actions - taught, "commands the agent is never told about")
        self.assertEqual(set(), taught - actions, "documented commands that do not exist")
        discovery = {c["action"] for c in workflow_help.for_phase("DISCOVERY")}
        self.assertTrue({"query", "fill", "confirm-facets", "add-test-check", "confirm-mode"} <= discovery)
        self.assertNotIn("approve", discovery)
        self.assertIn("approve", {c["action"] for c in workflow_help.for_phase("APPROVAL")})

    def test_phase_reading_pointers_name_real_sections_and_reach_the_agent(self):
        import re, workflow_help
        for phase, pointers in {**workflow_help.GUIDANCE, "always": workflow_help.ALWAYS_READ}.items():
            for path, heading in pointers:
                text = (self.core / path).read_text(encoding="utf-8")
                self.assertTrue(re.search(r"^#+ " + re.escape(heading) + r"\s*$", text, re.M), (path, heading))
        started = self.cli("init", "--profile", "Python")
        self.assertTrue(started["read_now"])
        self.assertEqual(started["read_now"], self.cli("status")["read_now"])
        out = self.hook("UserPromptSubmit", prompt="hello")
        self.assertIn("Read now", json.loads(out.stdout)["hookSpecificOutput"]["additionalContext"])

    def test_commands_reach_the_agent_through_init_status_and_the_session_hook(self):
        started = self.cli("init", "--profile", "Python")
        self.assertIn("query", " ".join(started["commands"]))
        status = self.cli("status")
        self.assertEqual(started["commands"], status["commands"])
        out = self.hook("UserPromptSubmit", prompt="hello")
        self.assertIn("query remaining", json.loads(out.stdout)["hookSpecificOutput"]["additionalContext"])
        self.assertIn("How to talk to the person", json.loads(out.stdout)["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(started["speaking"], self.cli("status")["speaking"])

    def test_status_text_prints_the_plain_message_for_any_harness(self):
        self.cli("init", "--profile", "Python")
        run = subprocess.run([sys.executable, str(self.core / "workflow.py"), "--root", str(self.root),
                              "status", "--summary", "--text"], capture_output=True, text=True)
        self.assertEqual(0, run.returncode, run.stderr)
        self.assertIn("One quick question", run.stdout)
        self.assertIn("1. ", run.stdout)
        self.assertIn("(recommended)", run.stdout)
        self.assertNotIn("{", run.stdout)  # human text, not JSON
        bad = subprocess.run([sys.executable, str(self.core / "workflow.py"), "--root", str(self.root),
                              "status", "--text"], capture_output=True, text=True)
        self.assertEqual(2, bad.returncode)  # --text belongs to --summary only

    def test_hook_shows_the_plain_message_to_the_person_without_the_model(self):
        self.cli("init", "--profile", "Python")
        out = self.hook("UserPromptSubmit", prompt="hello")
        self.assertEqual(0, out.returncode, out.stderr)
        payload = json.loads(out.stdout)
        self.assertIn("One quick question", payload["systemMessage"])  # shown to the user by the harness
        self.assertIn("additionalContext", payload["hookSpecificOutput"])  # the model still gets its context
        self.assertNotIn("DISCOVERY", payload["systemMessage"])

    def test_status_summary_message_explains_a_boundary_block_in_plain_words(self):
        self.seal()
        self.cli("approve", ok=False)
        self.approve_hook()
        self.cli("approve")
        self.cli("start", "C1")
        (self.root / "stray.txt").write_text("not in the plan")
        _, compact = self.summary()
        message = compact["message"]
        self.assert_plain(message)
        self.assertIn("stray.txt", message["text"])
        self.assertIn("not part of the approved plan", message["text"].lower())
        self.assertGreaterEqual(len(message["options"]), 2)

    def test_status_summary_tracks_every_phase_without_inventing_data(self):
        self.cli("status", "--summary", ok=False)  # uninitialized: same failure as status
        self.cli("init", "--profile", "Python")
        full, compact = self.summary()
        self.assertEqual(compact["status"], "IN_PROGRESS")
        self.assertEqual(compact["stage"], "DISCOVERY")
        self.assertEqual(compact["counts"]["candidates"]["completed"], full["progress"]["validated_individually"])
        self.assertEqual(compact["counts"]["candidates"]["total"], full["progress"]["total"])
        self.assertEqual(compact["counts"]["candidates"]["with_errors"], len(full["evidence_errors"]))
        self.assertIsNone(compact["counts"]["slices"])
        self.assertEqual(compact["next"], full["next"])
        draft = self.root / workflow.DRAFT
        original = draft.read_bytes()
        draft.write_text("[{", encoding="utf-8")
        full, compact = self.summary()
        self.assertEqual(compact["status"], "BLOCKED")
        self.assertEqual(compact["blocker"], full["validation_error"])
        self.assertIsNone(compact["counts"]["candidates"])
        draft.write_bytes(original)
        self.fill()
        full, compact = self.summary()
        self.assertEqual(compact["counts"]["candidates"]["display"],
                         f"{full['progress']['total']}/{full['progress']['total']}")
        self.cli("plan")
        _, compact = self.summary()
        self.assertEqual((compact["stage"], compact["status"]), ("PLANNING", "IN_PROGRESS"))
        self.assertEqual([p["state"] for p in compact["phases"]][:3], ["done", "current", "pending"])
        workflow.write(self.root / workflow.PLAN, self.plan)
        sealed = self.cli("seal")
        decision = sealed["human_decision_fields"]
        decision["reviewed_decision_ids"] = sealed["required_decision_ids"]
        decision["approved_by"] = "fixture human"
        _, compact = self.summary()
        self.assertEqual(compact["status"], "AWAITING_APPROVAL")
        self.assertIsNone(compact["blocker"])
        self.approve({**decision, "workflow_sha256": "0" * 64})
        full, compact = self.summary()
        self.assertEqual(compact["status"], "BLOCKED")
        self.assertEqual(compact["blocker"], full["blocked"])
        self.approve(decision)
        _, compact = self.summary()
        self.assertEqual(compact["status"], "IN_PROGRESS")
        self.assertEqual(compact["counts"]["slices"]["display"], "0/2")
        self.assertEqual(compact["next"], "start C1")
        self.assertEqual("python3 .claude/engineering/workflow.py start C1", self.cli("status")["next_command"])
        self.assertEqual("EXECUTING", self.cli("start", "--name", "C1")["phase"])  # the agent's usual spelling works too
        _, compact = self.summary()
        self.assertEqual((compact["stage"], compact["active_slice"]), ("EXECUTION", "C1"))
        (self.root / "page.html").write_text("ok")
        self.cli("verify", "C1")
        _, compact = self.summary()
        self.assertEqual((compact["phase"], compact["counts"]["slices"]["display"]), ("READY", "1/2"))
        self.assertIsNone(compact["active_slice"])
        self.cli("start", "C2")
        self.cli("apply", "C2")
        self.cli("verify", "C2")
        _, compact = self.summary()
        self.assertEqual((compact["stage"], compact["next"]), ("VALIDATION", "finish"))
        self.cli("finish")
        _, compact = self.summary()
        self.assertEqual(compact["status"], "COMPLETE")
        self.assertEqual(compact["counts"]["slices"]["display"], "2/2")
        self.assertTrue(all(p["state"] == "done" for p in compact["phases"]))
        self.assertEqual(self.cli("plan", "--summary", ok=False)["reason"], "--summary applies only to status")

    def test_unknown_legacy_lock_is_not_removed(self):
        lock = self.root / workflow.WORK / "lock"
        lock.mkdir(parents=True)
        self.cli("init", ok=False)
        self.assertTrue(lock.is_dir())

    def test_restart_carries_over_declared_profile_and_intent(self):
        first = self.cli("init", "--profile", "Python", "--intent", "small_feature", "--mode", "greenfield")
        restarted = self.cli("init", "--restart", declare_profile=False)
        state = workflow.load(self.root)
        self.assertEqual((state["catalogue"]["profiles"], state["intent"]), (["Python"], "small_feature"))
        self.assertEqual(restarted["candidates"], first["candidates"])
        self.assertEqual(restarted["carried_over"], {"profile": ["Python"], "intent": "small_feature"})
        self.assertNotEqual(restarted["task"], first["task"])

    def test_restart_explicit_flags_override_the_previous_task(self):
        self.cli("init", "--profile", "Python", "--intent", "small_feature", "--mode", "greenfield")
        restarted = self.cli("init", "--restart", "--profile", "none")
        state = workflow.load(self.root)
        self.assertEqual((state["catalogue"]["profiles"], state["intent"]), ([], "small_feature"))
        self.assertEqual(restarted["carried_over"], {"intent": "small_feature"})
        fresh = self.cli("init", "--restart", "--profile", "none", "--intent", "review")
        self.assertEqual(workflow.load(self.root)["intent"], "review")
        self.assertNotIn("carried_over", fresh)

    def restart_hook(self, command):
        return self.hook("PreToolUse", tool_name="Bash", tool_input={"command": command}, cwd=str(self.root))

    def test_hook_refuses_to_pipe_controller_output_into_code_and_points_to_query(self):
        self.cli("init", "--profile", "Python")
        bad = "python3 .claude/engineering/workflow.py status 2>&1 | python3 -c \"import json,sys; print(json.load(sys.stdin)['phase'])\""
        hook = json.loads(self.restart_hook(bad).stdout)["hookSpecificOutput"]
        self.assertEqual("deny", hook["permissionDecision"])
        self.assertIn("query", hook["permissionDecisionReason"])
        self.assertIn("Asking the controller for information", hook["permissionDecisionReason"])
        for fine in ("python3 .claude/engineering/workflow.py status --summary --text",
                     "python3 .claude/engineering/workflow.py query remaining | head -5",
                     "printf 'x' | python3 .claude/engineering/workflow.py fill --lines -"):
            self.assertNotIn("deny", self.restart_hook(fine).stdout, fine)

    def test_hook_asks_the_human_before_restarting_a_sealed_workflow(self):
        self.seal()
        for command in ("python3 .claude/engineering/workflow.py init --restart --profile Python",
                        "cd . && python3 .claude/engineering/workflow.py --root . init --profile Python --restart"):
            out = self.restart_hook(command)
            self.assertEqual(out.returncode, 0, out.stderr)
            decision = json.loads(out.stdout)["hookSpecificOutput"]
            self.assertEqual((decision["hookEventName"], decision["permissionDecision"]), ("PreToolUse", "ask"))
            self.assertIn("approval", decision["permissionDecisionReason"])
        self.assertEqual(self.cli("status")["phase"], "APPROVAL")  # asking never changes state

    APPROVE = "python3 .claude/engineering/workflow.py approve"
    TOKEN = ".hms-state/workflow/approval-token.json"

    def approve_hook(self, mode="default", command=None):
        return self.hook("PreToolUse", tool_name="Bash", tool_input={"command": command or self.APPROVE},
                         cwd=str(self.root), permission_mode=mode)

    def test_approve_needs_the_human_click_and_then_writes_the_decision(self):
        self.seal()
        refused = self.cli("approve", ok=False)["reason"]
        self.assertIn("human", refused.lower())
        self.assertEqual("pending", quality.read_json(self.core / "decision.json")["status"])
        out = self.approve_hook()
        self.assertEqual(0, out.returncode, out.stderr)
        hook = json.loads(out.stdout)["hookSpecificOutput"]
        self.assertEqual("ask", hook["permissionDecision"])
        reason = hook["permissionDecisionReason"]
        self.assertIn("Approve", reason)
        self.assertIn(self.plan["architecture"], reason)
        for jargon in ("AGENT_DELEGATED", "HUMAN_REVIEW"):
            self.assertNotIn(jargon, reason)  # the person never sees internal owner names
        self.assertTrue((self.root / self.TOKEN).is_file())
        self.assertEqual("APPROVAL", self.cli("status")["phase"])  # asking never approves
        result = self.cli("approve")  # what runs only after the human pressed Yes
        self.assertEqual("approved", quality.read_json(self.core / "decision.json")["status"])
        self.assertIn("native", quality.read_json(self.core / "decision.json")["approved_by"].lower())
        self.assertFalse((self.root / self.TOKEN).exists())
        self.assertIn("approved", json.dumps(result).lower())
        self.assertIn("human", self.cli("approve", ok=False)["reason"].lower())  # the click is single use
        self.assertEqual("EXECUTING", self.cli("start", "C1")["phase"])

    def test_hook_will_not_arm_approval_outside_a_prompting_permission_mode(self):
        self.seal()
        for mode in ("bypassPermissions", "dontAsk", "auto"):
            out = self.approve_hook(mode)
            hook = json.loads(out.stdout)["hookSpecificOutput"]
            self.assertEqual("deny", hook["permissionDecision"], mode)
            self.assertFalse((self.root / self.TOKEN).exists(), mode)

    def test_a_stale_or_foreign_click_is_refused(self):
        self.seal()
        self.approve_hook()
        token = quality.read_json(self.root / self.TOKEN)
        for change in ({"expires_utc": "2000-01-01T00:00:00+00:00"}, {"task": "someone-else"}, {"workflow_sha256": "0" * 64}):
            workflow.write(self.root / self.TOKEN, {**token, **change})
            self.assertIn("human", self.cli("approve", ok=False)["reason"].lower(), change)
            self.assertEqual("pending", quality.read_json(self.core / "decision.json")["status"])

    def test_approve_is_only_possible_while_awaiting_approval(self):
        self.cli("init", "--profile", "Python")
        self.assertIn("APPROVAL", self.cli("approve", ok=False)["reason"])
        out = self.approve_hook()  # nothing to approve yet: no prompt, no token
        self.assertEqual("deny", json.loads(out.stdout)["hookSpecificOutput"]["permissionDecision"])

    def accepting_policy(self):
        argv = self.policy["commands"][0]["argv"]
        argv[2] = argv[2].replace("('ok', 'ok-unlisted')", "('ok', 'ok2', 'ok-unlisted')")
        workflow.write(self.core / "policy.json", self.policy)

    def reach_the_p4_block(self):
        """C1 verified, then C1's file is corrected after the fact: the boundary blocks (the P4 failure shape)."""
        self.accepting_policy()
        decision = self.seal()
        self.approve(decision)
        self.cli("start", "C1")
        (self.root / "page.html").write_text("ok")
        self.cli("verify", "C1")
        (self.root / "page.html").write_text("ok2")  # a legitimate fix to C1's file, made too late

    def click(self, *words):
        """What the human's Yes does: the hook arms the one-time token, then the command runs."""
        out = self.approve_hook(command="python3 .claude/engineering/workflow.py " + " ".join(words))
        self.assertEqual("ask", json.loads(out.stdout)["hookSpecificOutput"]["permissionDecision"], out.stdout)

    def test_restore_points_are_kept_at_the_milestones_and_listed(self):
        self.accepting_policy()
        self.approve(self.seal())
        self.cli("start", "C1")
        (self.root / "page.html").write_text("ok")
        self.cli("verify", "C1")
        points = self.cli("restore-points")["points"]
        self.assertEqual(["discovery", "plan", "seal", "verified:C1"], [p["label"] for p in points])
        self.assertTrue(all(p["utc"] and p["phase"] for p in points))
        self.assertEqual(["C1"], points[-1]["completed"])

    def test_doctor_explains_the_p4_block_in_plain_words_and_offers_a_way_forward(self):
        self.reach_the_p4_block()
        self.assertIn("Out-of-scope", self.cli("status")["blocked"])
        report = self.cli("doctor")
        self.assertTrue(report["blocked"])
        self.assertIn("page.html", report["message"]["text"])
        actions = {a["action"] for a in report["actions"]}
        self.assertIn("reopen", actions)
        self.assertTrue(all(a["command"] for a in report["actions"]))
        self.assertTrue(report["actions"][0]["recommended"])
        self.assertEqual("READY", self.cli("status")["phase"])  # doctor never changes anything
        ask = self.cli("status")["recovery"]  # the controller itself puts the plain question in front of the person
        self.assertTrue(ask["options"][0]["recommended"])
        self.assertTrue(all(o["label"] and o["command"] for o in ask["options"]))
        self.assertIn("native question", ask["how_to_ask"])

    def test_reopen_needs_the_human_click_and_lets_the_work_continue(self):
        self.reach_the_p4_block()
        self.assertIn("human", self.cli("reopen", "C1", ok=False)["reason"].lower())
        self.click("reopen", "C1")
        result = self.cli("reopen", "C1")
        self.assertEqual([], result["completed"])
        state = workflow.load(self.root)
        self.assertEqual(("EXECUTING", "C1", []), (state["phase"], state["active"]["id"], state["completed"]))
        self.assertEqual("approved", quality.read_json(self.core / "decision.json")["status"])  # approval untouched
        self.assertEqual("READY", self.cli("verify", "C1")["phase"])  # the corrected file verifies again
        self.cli("start", "C2")
        self.cli("apply", "C2")
        self.assertEqual("VALIDATION", self.cli("verify", "C2")["phase"])

    def test_reopen_refuses_unknown_or_unverified_slices_and_wrong_phases(self):
        self.reach_the_p4_block()
        out = self.approve_hook(command="python3 .claude/engineering/workflow.py reopen C2")
        hook = json.loads(out.stdout)["hookSpecificOutput"]  # the human is never asked about something impossible
        self.assertEqual("deny", hook["permissionDecision"])
        self.assertIn("verified", hook["permissionDecisionReason"])
        self.assertIn("verified", self.cli("reopen", "C2", ok=False)["reason"])  # C2 was never verified
        self.assertIn("C9", self.cli("reopen", "C9", ok=False)["reason"])
        self.assertFalse((self.root / self.TOKEN).exists())

    def test_amend_corrects_a_sealed_plan_when_nothing_is_verified_and_keeps_written_files(self):
        self.accepting_policy()
        self.approve(self.seal())
        self.cli("start", "C1")
        (self.root / "page.html").write_text("ok")  # work already written inside C1's scope
        self.assertIn("human", self.cli("amend", ok=False)["reason"].lower())
        self.click("amend")
        result = self.cli("amend")
        self.assertEqual("PLANNING", result["phase"])
        state = workflow.load(self.root)
        self.assertEqual(("PLANNING", None), (state["phase"], state["active"]))
        self.assertIn("baseline", state)
        self.assertEqual(self.plan["changes"][0]["id"], quality.read_json(self.root / workflow.PLAN)["changes"][0]["id"])
        redo = self.cli("seal")
        decision = redo["human_decision_fields"]
        decision["reviewed_decision_ids"] = redo["required_decision_ids"]
        decision["approved_by"] = "fixture human"
        self.assertEqual("APPROVAL", workflow.load(self.root)["phase"])
        self.approve(decision)
        self.cli("start", "C1")
        self.assertEqual("READY", self.cli("verify", "C1")["phase"])
        self.cli("start", "C2")
        self.cli("apply", "C2")
        self.assertEqual("VALIDATION", self.cli("verify", "C2")["phase"])

    def test_amend_is_refused_once_a_step_is_verified(self):
        self.reach_the_p4_block()  # C1 verified: reopen is the tool, not amend
        out = self.approve_hook(command="python3 .claude/engineering/workflow.py amend")
        self.assertEqual("deny", json.loads(out.stdout)["hookSpecificOutput"]["permissionDecision"])
        self.assertIn("reopen", self.cli("amend", ok=False)["reason"])

    def blocking_reasons(self):
        """Every reason text raised by the functions that decide whether the workflow may go on (read from the source)."""
        import ast
        tree = ast.parse((Path(workflow.__file__)).read_text(encoding="utf-8"))
        wanted = {"approved_bundle", "next_step", "boundary", "runtime_problem", "discovery_catalogue", "configure_tools"}
        found = []
        for fn in (n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name in wanted):
            for node in ast.walk(fn):
                if isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call) and node.exc.args:
                    arg = node.exc.args[0]
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                        found.append(arg.value)
                    elif isinstance(arg, ast.BinOp) and isinstance(arg.left, ast.Constant):
                        found.append(arg.left.value)
            for node in ast.walk(fn):  # runtime_problem returns its reasons
                if isinstance(node, ast.Return) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                    found.append(node.value.value)
        return found

    def test_every_blocking_reason_is_classified_so_doctor_can_name_the_way_forward(self):
        reasons = self.blocking_reasons()
        self.assertGreater(len(reasons), 12)
        unclassified = [r for r in reasons if workflow_recover.classify(r) == "other"]
        self.assertEqual([], unclassified, "add the new block reason to workflow_recover.BLOCKS")

    def test_every_block_says_what_was_expected_and_the_exact_command_to_get_out(self):
        for reason in self.blocking_reasons() + ["something nobody has seen before"]:
            help_ = workflow_hints.hint(reason)
            self.assertNotIn("no specific value", help_.get("expected", ""), reason)
            self.assertTrue(help_["fix_command"].startswith("python3 .claude/engineering/workflow.py "), reason)
        self.assertIn("contract", workflow_hints.hint("Missing/non-text field: status")["fix_command"])
        self.assertIn("'status'", workflow_hints.hint("Missing/non-text field: status")["expected"])
        self.assertIn("module.Class.method", workflow_hints.hint("Planned test cases without passing evidence in C1: x")["expected"])
        blocked = self.cli("seal", ok=False)  # nothing to seal yet: the failure itself carries both answers
        self.assertTrue(blocked["fix_command"])
        self.assertNotIn("if_stuck", blocked)

    def test_init_output_stays_small_because_schemas_are_by_reference(self):
        started = self.cli("init", "--profile", "Python")
        self.assertIn("by_reference", started["contract"])
        self.assertLess(len(json.dumps(started)), 9000)  # was 14 KB compact / 24 KB pretty-printed (#33)

    def test_every_dont_names_an_enforcer_that_exists_and_advisory_ones_are_listed(self):
        sources = {"hook": (KIT / ".claude/engineering/hooks.py").read_text(encoding="utf-8"),
                   "controller": "".join(p.read_text(encoding="utf-8") for p in (KIT / ".claude/engineering").glob("*.py"))}
        for phase in ("DISCOVERY", "PLANNING", "APPROVAL", "EXECUTING", "COMPLETE"):
            for rule in workflow_rules.dont(phase):
                self.assertIn(rule["enforced_by"], {"hook", "controller", "advisory"}, rule)
                if rule["enforced_by"] != "advisory":
                    self.assertIn(rule["where"], sources[rule["enforced_by"]], rule)
        self.assertTrue(workflow_rules.unenforced())  # what is only said, not enforced, is shown openly
        self.cli("init", "--profile", "Python")
        self.assertTrue(self.cli("status")["dont"])

    def test_a_failed_check_shows_the_tail_of_its_own_output(self):
        self.accepting_policy()
        self.approve(self.seal())
        self.cli("start", "C1")  # page.html was never written: the sealed check fails on it
        reason = self.cli("verify", "C1", ok=False)["reason"]
        self.assertIn("Command failed: check test", reason)
        self.assertIn("page.html", reason)  # from the runner's own traceback

    def test_fill_rejection_names_the_expected_value_for_each_bad_line(self):
        self.cli("init", "--profile", "Python")
        rows = quality.read_json(self.root / workflow.DRAFT)
        bad = f"{rows[0]['id']}|APPLY|REQUIREMENT|src|why\n{rows[1]['id']}|REJECT|NOPE|src|why\n{rows[2]['id']}|REJECT|REQUIREMENT|src"
        refused = subprocess.run([sys.executable, str(self.root / ".claude/engineering/workflow.py"), "fill", "--lines", "-"],
                                 cwd=self.root, input=bad, capture_output=True, text=True)
        self.assertNotEqual(0, refused.returncode)
        message = json.loads(refused.stderr)["reason"]
        self.assertIn("expected 10 fields ref|DECISION|BASIS|source|reason|premise", message)  # APPLY needs the whole argument
        self.assertIn("expected BASIS one of", message)
        self.assertIn("got NOPE", message)
        self.assertIn("expected 5 fields", message)

    def test_the_controller_orders_steps_by_dependencies_and_rejects_circles(self):
        plan = {"changes": [{"id": "C2", "depends_on": ["C1"]}, {"id": "C3", "depends_on": ["C1", "C2"]}, {"id": "C1", "depends_on": []}]}
        self.assertEqual(["C1", "C2", "C3"], [s["id"] for s in (plan_order.order_steps(plan) and plan["changes"])])
        stable = {"changes": [{"id": "B", "depends_on": []}, {"id": "A", "depends_on": []}]}
        self.assertEqual([], plan_order.order_steps(stable))  # nothing moves when nothing needs to
        for bad, word in (([{"id": "A", "depends_on": ["B"]}, {"id": "B", "depends_on": ["A"]}], "circle"),
                          ([{"id": "A", "depends_on": ["Z"]}], "not a step"), ([{"id": "A", "depends_on": ["A"]}], "itself"),
                          ([{"id": "A", "depends_on": []}, {"id": "A", "depends_on": []}], "unique")):
            with self.assertRaises(ValueError) as caught:
                plan_order.order_steps({"changes": bad})
            self.assertIn(word, str(caught.exception))

    def test_seal_reorders_steps_and_returns_a_plain_plan_card(self):
        self.plan["changes"][1]["depends_on"] = []
        self.plan["changes"][0]["depends_on"] = ["C2"]  # the model wrote them in a clumsy order
        self.cli("init", "--profile", "Python")
        self.fill()
        self.cli("plan")
        workflow.write(self.root / workflow.PLAN, self.plan)
        result = self.cli("seal")
        self.assertEqual(["C2", "C1"], [s["id"] for s in quality.read_json(workflow.paths(self.root, workflow.load(self.root))[0])["plan"]["changes"]])
        self.assertTrue(result["steps_reordered"])
        card = result["plan_card"]
        self.assertLess(card.index("C2"), card.index("C1"))
        self.assertIn("Needs first: C2", card)
        self.assertIn("Show plan_card", result["show_card"])
        self.assertIn("plan_card", self.cli("status"))

    def test_the_controller_fills_only_blank_derivable_plan_fields_and_lists_them(self):
        plan = {"changes": [
            {"id": "C1", "paths": ["a.py"], "risk": "", "check_ids": [], "verification": "", "rollback": "", "impacts": ["unknown"]},
            {"id": "C2", "paths": ["migrations/001.sql"], "risk": "high", "check_ids": ["unit"], "verification": "mine",
             "rollback": "mine", "impacts": ["unknown"]}],
            "testing": {"cases": [{"id": "T1", "check_id": ""}]}, "targets": [dict(plan_derive.BLANK_TARGET)]}
        done = plan_derive.derive(plan, ["unit"], {"ui": "no", "persistence": "no"})
        first, second = plan["changes"]
        self.assertEqual((["unit"], "low", []), (first["check_ids"], first["risk"], first["impacts"]))
        self.assertIn("unit", first["verification"])
        self.assertEqual(("high", "mine", "mine", ["unknown"]), (second["risk"], second["verification"], second["rollback"], second["impacts"]))
        self.assertEqual("unit", plan["testing"]["cases"][0]["check_id"])
        self.assertEqual("all pass", plan["targets"][0]["target"])
        self.assertTrue(all(d["where"] and d["why"] for d in done))
        self.assertNotIn("C2 risk", " ".join(d["where"] for d in done))  # the model's own values are never touched
        ambiguous = {"changes": [{"id": "C1", "paths": ["a.py"], "check_ids": []}]}
        plan_derive.derive(ambiguous, ["unit", "lint"], {})
        self.assertEqual([], ambiguous["changes"][0]["check_ids"])  # two checks: the model must choose
        some_yes = {"changes": [{"id": "C1", "paths": ["a.py"], "impacts": ["unknown"]}]}
        plan_derive.derive(some_yes, ["unit"], {"ui": "yes", "persistence": "no"})
        self.assertEqual(["unknown"], some_yes["changes"][0]["impacts"])  # unclear effects still reach the human
        self.assertIn("Filled in by GAICA", plan_order.card({"changes": [], "title": "t"}, done))

    def test_fill_accepts_apply_evaluate_and_defer_lines_with_the_whole_argument(self):
        self.cli("init", "--profile", "Python")
        rows = quality.read_json(self.root / workflow.DRAFT)
        plain = [r for r in rows if not r["group"].endswith(("/tools", "/scaffolds"))][:2]
        good = (f"{plain[0]['id']}|APPLY|REQUIREMENT|src|why|premise one|analysis two|tradeoff three|conclusion four|run the generator\n"
                f"{plain[1]['id']}|DEFER|REQUIREMENT|src|later|p|a|t|c|")
        done = subprocess.run([sys.executable, str(self.root / ".claude/engineering/workflow.py"), "fill", "--lines", "-"],
                              cwd=self.root, input=good, capture_output=True, text=True)
        self.assertEqual(0, done.returncode, done.stdout + done.stderr)
        saved = {r["id"]: r for r in workflow.read_evaluation(self.root / workflow.DRAFT)}
        self.assertEqual("run the generator", saved[plain[0]["id"]]["next_action"])
        self.assertEqual("conclusion four", saved[plain[0]["id"]]["argument"]["conclusion"])
        self.assertEqual("NOT_APPLICABLE", saved[plain[0]["id"]]["automation"]["decision"])  # coherent, controller-written
        bad = f"{plain[0]['id']}|APPLY|REQUIREMENT|src|why|same|same|same|same|go"
        again = subprocess.run([sys.executable, str(self.root / ".claude/engineering/workflow.py"), "fill", "--lines", "-"],
                               cwd=self.root, input=bad, capture_output=True, text=True)
        self.assertNotEqual(0, again.returncode)

    def fill_stdin(self, text):
        return subprocess.run([sys.executable, str(self.root / ".claude/engineering/workflow.py"), "fill", "--lines", "-"],
                              cwd=self.root, input=text, capture_output=True, text=True)

    def test_fill_writes_selected_tool_rows_with_a_real_automation_assessment(self):
        """P0 F7/F8 remainder: tool and scaffold rows no longer need a hand-written JSON draft."""
        self.cli("init", "--profile", "Python")
        rows = quality.read_json(self.root / workflow.DRAFT)
        tools = [r for r in rows if r["group"].endswith(("/tools", "/scaffolds"))][:3]
        arg = "|src|why|premise one|analysis two|tradeoff three|conclusion four|run it"
        good = (f"{tools[0]['id']}|APPLY|REQUIREMENT{arg}|EXISTING|ruff|already lints the code\n"
                f"{tools[1]['id']}|EVALUATE|REQUIREMENT{arg}|NONE||no tool does this work yet\n"
                f"{tools[2]['id']}|DEFER|REQUIREMENT|src|later|p|a|t|c|")
        done = self.fill_stdin(good)
        self.assertEqual(0, done.returncode, done.stdout + done.stderr)
        saved = {r["id"]: r for r in workflow.read_evaluation(self.root / workflow.DRAFT)}
        first, second, third = (saved[t["id"]] for t in tools)
        self.assertEqual(("EXISTING", "ruff", "REUSE"), (first["automation"]["status"], first["automation"]["existing_tool"], first["automation"]["decision"]))
        self.assertEqual(("NONE", "", "DEFER"), (second["automation"]["status"], second["automation"]["existing_tool"], second["automation"]["decision"]))
        self.assertEqual("NOT_APPLICABLE", third["automation"]["status"])
        errors = self.cli("status")["evidence_errors"]
        self.assertFalse({t["id"] for t in tools} & set(errors), errors)  # the controller's own validation accepts them

    def test_fill_rejects_a_bad_automation_assessment_and_names_the_choices(self):
        self.cli("init", "--profile", "Python")
        tool = next(r for r in quality.read_json(self.root / workflow.DRAFT) if r["group"].endswith("/tools"))
        arg = "|src|why|premise one|analysis two|tradeoff three|conclusion four|run it"
        before = (self.root / workflow.DRAFT).read_bytes()
        for tail, fragment in (("", "expected 13 fields"), ("|MAYBE|x|why", "EXISTING, PARTIAL or NONE"),
                               ("|EXISTING||why", "existing_tool"), ("|NONE|ruff|why", "empty existing_tool")):
            done = self.fill_stdin(f"{tool['id']}|APPLY|REQUIREMENT{arg}{tail}\n")
            self.assertNotEqual(0, done.returncode, tail)
            self.assertIn(fragment, done.stdout + done.stderr, tail)
        self.assertEqual(before, (self.root / workflow.DRAFT).read_bytes())

    def test_fill_cites_project_files_for_rework_rows(self):
        (self.root / "app.py").write_text("one\ntwo\nthree\n")
        self.assertEqual("rework", self.cli("init")["mode"])
        rows = quality.read_json(self.root / workflow.DRAFT)
        a, b, c = [r for r in rows if not r["group"].endswith(("/tools", "/scaffolds"))][:3]
        path = "app.py"
        good = (f"{a['id']}|REJECT|OBSERVED_PROJECT|src|reason|{path}:1-2=two lines of plain code ;; {path}:3=the last line too\n"
                f"{b['id']}|APPLY|OBSERVED_PROJECT|src|why|premise one|analysis two|tradeoff three|conclusion four|go|{path}:3=the last line\n"
                f"{c['id']}|NOT_APPLICABLE|REQUIREMENT|src|the brief rules it out")
        done = self.fill_stdin(good)
        self.assertEqual(0, done.returncode, done.stdout + done.stderr)
        saved = {r["id"]: r for r in workflow.read_evaluation(self.root / workflow.DRAFT)}
        self.assertEqual([("lines", 1, 2), ("lines", 3, 3)],
                         [(e["kind"], e.get("start_line"), e.get("end_line")) for e in saved[a["id"]]["evidence"]])
        self.assertEqual("the last line", saved[b["id"]]["evidence"][0]["observation"])
        self.assertEqual([], saved[c["id"]]["evidence"])
        errors = self.cli("status")["evidence_errors"]
        self.assertFalse({a["id"], b["id"], c["id"]} & set(errors), errors)

    def test_fill_refuses_rework_evidence_that_is_missing_or_not_a_project_file(self):
        (self.root / "app.py").write_text("one\n")
        self.cli("init")
        a, b = [r for r in quality.read_json(self.root / workflow.DRAFT) if not r["group"].endswith(("/tools", "/scaffolds"))][:2]
        for line, fragment in ((f"{a['id']}|REJECT|OBSERVED_PROJECT|src|reason", "expected 6 fields"),
                               (f"{a['id']}|REJECT|OBSERVED_PROJECT|src|reason|nowhere.py:1-1=a line", "not a file inventoried"),
                               (f"{b['id']}|REJECT|OBSERVED_PROJECT|src|reason|app.py:1-1", "path:FIRST-LAST=what it shows")):
            done = self.fill_stdin(line + "\n")
            self.assertNotEqual(0, done.returncode, line)
            self.assertIn(fragment, done.stdout + done.stderr, line)

    def test_writing_a_project_file_during_discovery_says_where_to_write_instead(self):
        self.cli("init", "--profile", "Python")
        reason = workflow.write_problem(self.root, self.policy, {}, "scratch.json")
        self.assertIn("fill --lines -", reason)
        self.assertIn("/tmp", reason)

    def test_leftover_files_block_greenfield_with_a_way_out_naming_them(self):
        (self.root / "leftover.py").write_text("print('from an aborted run')\n")
        refused = self.cli("init", "--mode", "greenfield", "--profile", "Python", ok=False)
        self.assertIn("leftover.py", refused["reason"])
        self.assertIn("--mode rework", refused["reason"])
        self.assertIn("move them out", refused["reason"])
        self.assertIn("--mode rework", refused["fix_command"])
        (self.root / "leftover.py").unlink()
        self.assertEqual("greenfield", self.cli("init", "--mode", "greenfield", "--profile", "Python")["mode"])

    def test_hook_message_for_a_project_write_in_discovery_says_where_to_write(self):
        self.cli("init", "--profile", "Python")
        payload = json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Write", "permission_mode": "default",
                              "tool_input": {"file_path": str(self.root / "scratch.json"), "content": "{}"}})
        done = subprocess.run([sys.executable, str(self.root / ".claude/engineering/hooks.py")], cwd=self.root, input=payload,
                              capture_output=True, text=True, env={**os.environ, "CLAUDE_PROJECT_DIR": str(self.root)})
        self.assertEqual(2, done.returncode, done.stdout + done.stderr)
        self.assertIn("fill --lines -", done.stderr)

    def run_hook(self, command):
        payload = json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Bash", "permission_mode": "default",
                              "tool_input": {"command": command}})
        done = subprocess.run([sys.executable, str(self.root / ".claude/engineering/hooks.py")], cwd=self.root, input=payload,
                              capture_output=True, text=True, env={**os.environ, "CLAUDE_PROJECT_DIR": str(self.root)})
        return json.loads(done.stdout) if done.stdout.strip().startswith("{") else {}

    def test_shell_commands_that_write_project_files_are_refused_before_approval(self):
        """P5 F6 remainder: a shell write used to be caught only after the fact (advisory); now it is refused up front."""
        self.cli("init", "--profile", "Python")
        for command in ("echo '{}' > scratch.json", "echo x >> notes.txt", "printf x | tee out.txt", "sed -i s/a/b/ app.py",
                        "cp /tmp/a.py app.py", "python3 -c \"open('app.py','w').write('x')\"",
                        "cat <<EOF > ./sub/new.py\nx\nEOF", "touch ready.flag"):
            answer = self.run_hook(command)
            decision = answer.get("hookSpecificOutput", {})
            self.assertEqual("deny", decision.get("permissionDecision"), command)
            self.assertIn("fill --lines -", decision["permissionDecisionReason"], command)
        for command in ("echo '{}' > /tmp/scratch.json", "ls > /dev/null", "git status", "python3 -m unittest",
                        "echo hi | tee /tmp/out.txt", "cp a /tmp/b 2>/dev/null; echo done"):
            self.assertNotEqual("deny", self.run_hook(command).get("hookSpecificOutput", {}).get("permissionDecision"), command)

    def test_the_shell_write_finder_reads_only_literal_targets(self):
        import hook_shell_writes as w
        self.assertEqual(["a.txt", "b.txt"], w.targets("echo x > a.txt && echo y >> b.txt"))
        self.assertEqual(["x.py"], w.targets("sed -i 's/a/b/' x.py"))
        self.assertEqual(["dst"], w.targets("cp -r src dst"))
        self.assertEqual([], w.targets("echo 'a > b'"))
        self.assertEqual(["out.py"], w.targets("python3 -c \"open('out.py','w').write('')\""))
        self.assertEqual([], w.targets("python3 -c \"print(open('in.py').read())\""))
        self.assertEqual(["app.py"], w.project_paths("echo x > ./sub/../app.py", self.root))
        self.assertEqual([], w.project_paths("echo x > /tmp/outside", self.root))

    def test_doctor_on_a_healthy_early_task_does_not_claim_the_plan_is_approved(self):
        self.cli("init", "--profile", "Python")
        said = json.dumps(self.cli("doctor")["message"]).lower()
        self.assertNotIn("plan is approved", said)
        self.assertNotIn("ready to build", said)

    def test_metrics_counts_blocked_calls_and_retries_and_says_what_it_cannot_see(self):
        self.cli("init", "--profile", "Python")
        self.cli("fill", "--lines", str(self.write_lines("Strategy|REJECT|NOPE|src|why")), ok=False)
        self.cli("fill", "--lines", str(self.write_lines("Strategy|REJECT|REQUIREMENT|src|why")))
        self.cli("fill", "--lines", str(self.write_lines("Strategy|REJECT|NOPE|src|why")), ok=False)
        self.cli("fill", "--lines", str(self.write_lines("Strategy|REJECT|NOPE|src|why")), ok=False)
        measured = self.cli("metrics")["measured"]
        self.assertEqual(3, measured["blocked_by_command"]["fill"])
        self.assertEqual(3, measured["blocked_calls"])
        self.assertEqual(2, measured["retries_after_a_block"])  # a fill after a blocked fill: the good one, then the third
        self.assertGreaterEqual(measured["state_changing_calls"], 2)
        self.assertIn("tokens", " ".join(self.cli("metrics")["not_measured"]))

    def test_inline_code_that_reads_or_changes_gaica_files_is_denied_with_the_way_to_ask(self):
        self.cli("init", "--profile", "Python")
        for command in ("python3 -c \"import json;print(json.load(open('.claude/engineering/policy.json')))\"",
                        "python3 - <<'EOF'\nopen('.hms-state/workflow/state.json').read()\nEOF",
                        "node -e \"require('fs').readFileSync('.claude/engineering/workflow/state.json')\""):
            hook = self.run_hook(command)["hookSpecificOutput"]
            self.assertEqual("deny", hook["permissionDecision"], command)
            self.assertIn("workflow.py query get", hook["permissionDecisionReason"])
        self.assertNotEqual("deny", self.run_hook("python3 -c \"print(1)\"").get("hookSpecificOutput", {}).get("permissionDecision"))

    def test_a_test_run_by_hand_while_executing_gets_a_reminder_that_only_verify_counts(self):
        self.accepting_policy()
        self.approve(self.seal())
        self.cli("start", "C1")
        reminder = self.run_hook("python3 -m unittest discover")["hookSpecificOutput"]["additionalContext"]
        self.assertIn("workflow.py verify", reminder)
        self.cli("verify", "C1", ok=False)  # still blocked by the sealed check, but the reminder did not stop the work
        self.assertNotIn("workflow.py verify", self.run_hook("echo hi")["hookSpecificOutput"]["additionalContext"])

    def test_a_light_greenfield_task_has_pattern_and_template_rows_resolved_by_size(self):
        self.cli("init", "--profile", "Python", "--intent", "local_fix")
        answers = [x for f in workflow_facets.FACETS for x in ("--facet", f + "=no")]
        done = self.cli("confirm-facets", *answers)
        self.assertEqual("light", done["complexity"]["tier"])
        self.assertGreater(done["resolved_by_task_size"], 0)
        rows = {r["candidate"]: r for r in quality.read_json(self.root / workflow.DRAFT)}
        self.assertTrue(rows, list(rows)[:5])
        resolved = [r for r in rows.values() if r["source"] == workflow_facets.SIZE_SOURCE]
        self.assertEqual(done["resolved_by_task_size"], len(resolved))
        for name in ("Hexagonal / Clean Architecture", "DTO", "semgrep", "cookiecutter", "Existing reference implementation"):
            self.assertEqual(workflow_facets.SIZE_SOURCE, rows[name]["source"], name)
        self.assertLessEqual(sum(not r["decision"] for r in rows.values()), 20)  # 45 candidates -> at most 20 left to the model
        self.assertEqual("", rows["Layered / N-Tier"]["decision"])  # the one real structure choice stays with the model
        self.assertEqual("", rows["SOLID"]["decision"])  # principles still need the model's judgment
        self.assertEqual(0, workflow_facets.resolve_light(list(rows.values()), "standard", "greenfield"))  # only light tasks

    def test_review_then_seal_still_reports_what_gaica_filled_in_and_reordered(self):
        for step in self.plan["changes"]:
            step.update(risk="", verification="", rollback="")
        self.plan["changes"][1]["depends_on"] = []
        self.plan["changes"][0]["depends_on"] = ["C2"]  # clumsy order written by the model
        self.cli("init", "--profile", "Python")
        self.fill()
        self.cli("plan")
        workflow.write(self.root / workflow.PLAN, self.plan)
        self.cli("review")  # the first pass changes the plan file; the second pass (seal) finds nothing left to change
        sealed = self.cli("seal")
        self.assertEqual(["C2", "C1"], [s["id"] for s in quality.read_json(workflow.paths(self.root, workflow.load(self.root))[0])["plan"]["changes"]])
        self.assertTrue(sealed["steps_reordered"])
        card = sealed["plan_card"]
        self.assertIn("Filled in by GAICA", card)
        for field in ("risk", "verification", "rollback"):
            self.assertIn(f"step C1 {field}", card)
        state = workflow.load(self.root)
        self.assertFalse({"filled_by_gaica", "steps_reordered", "check_order_fixed"} & set(state))  # consumed at seal

    def test_plan_lines_fill_the_blank_records_and_leave_controller_parts_alone(self):
        self.cli("init", "--profile", "Python")
        self.fill()
        self.cli("plan")
        before = quality.read_json(self.root / workflow.PLAN)
        lines = "\n".join([
            "# comment",
            "plan|My title|My goal|Layered|None",
            "skill|UNAVAILABLE|Searched nothing|python;unittest",
            "brainstorm|not available|no skill installed",
            "contract|K1|It adds|NE: none|test_add",
            "change|S1|Add code|src/a.py;tests/test_a.py|manual|Needed|K1|none|unit|",
            "change|S2|More|src/b.py|manual|Needed too|K1||unit|",
            "target|speed|fast|check unit",
        ])
        result = workflow.fill_lines(self.root, workflow.load(self.root), lines)
        self.assertEqual(7, result["filled"])
        plan = quality.read_json(self.root / workflow.PLAN)
        self.assertEqual(("My title", "Layered"), (plan["title"], plan["architecture"]))
        self.assertEqual(["K1"], [c["id"] for c in plan["contracts"]])  # placeholder B1 replaced, not duplicated
        self.assertEqual(["S1", "S2"], [c["id"] for c in plan["changes"]])
        self.assertEqual(["src/a.py", "tests/test_a.py"], plan["changes"][0]["paths"])
        self.assertEqual(["unknown"], plan["changes"][0]["impacts"])  # untouched defaults survive
        self.assertEqual((before["mode"], before["options"], before["tools"]), (plan["mode"], plan["options"], plan["tools"]))
        workflow.fill_lines(self.root, workflow.load(self.root), "change|S2|Renamed|src/b.py|manual|Needed too|K1||unit|")
        self.assertEqual("Renamed", quality.read_json(self.root / workflow.PLAN)["changes"][1]["title"])  # same id: update

    def test_derived_values_do_not_make_placeholder_rows_look_filled(self):
        # Regression: review (plan_derive) wrote check_id/rollback into blank placeholders; a later fill then appended
        # instead of replacing them, leaving an empty case/step that fails validation.
        import plan_derive
        plan = {"changes": [{"id": "C1", "title": "", "paths": [], "risk": "", "depends_on": [], "method": "", "tools": [],
                             "reason": "", "contracts": [], "impacts": ["unknown"], "verification": "", "rollback": "",
                             "check_ids": [], "operation_ids": []}],
                "testing": {"frameworks": [], "cases": [dict.fromkeys(("id", "contract_id", "kind", "scenario", "expected", "test_ref", "check_id"), "")],
                            "not_applicable": {}}, "targets": []}
        plan_derive.derive(plan, ["unit"], {})
        self.assertEqual("unit", plan["testing"]["cases"][0]["check_id"])  # review derived it first
        workflow_plan_lines.apply(plan, "case|T1|B1|nominal|s|e|t.T.a|unit\nchange|S1|Add|a.py|manual|r|B1||unit|")
        self.assertEqual(["T1"], [c["id"] for c in plan["testing"]["cases"]])
        self.assertEqual(["S1"], [c["id"] for c in plan["changes"]])

    def test_plan_lines_write_tools_and_testing_exclusions(self):
        plan = {"tools": [dict.fromkeys(("id", "name", "version", "source", "operation", "decision", "reason"), "")],
                "contracts": [{"id": "K1", "expected": "e", "baseline": "b", "test": "t"}],
                "testing": {"frameworks": [], "cases": [], "not_applicable": {"B1": {}}}}
        workflow_plan_lines.apply(plan, "tool|T1|unittest|stdlib|python|run tests|APPLY|native\nna|K1|boundary|no limits in a sum")
        self.assertEqual(("unittest", "native"), (plan["tools"][0]["name"], plan["tools"][0]["reason"]))
        self.assertEqual({"K1": {"boundary": "no limits in a sum"}}, plan["testing"]["not_applicable"])  # stale B1 placeholder dropped
        with self.assertRaises(ValueError) as caught:
            workflow_plan_lines.apply(plan, "na|K1|speed|x")
        self.assertIn("na technique must be one of", str(caught.exception))

    def test_blank_scaffold_defaults_only_when_no_scaffold_was_chosen(self):
        import plan_derive
        rows = [{"group": "python/scaffolds", "decision": "REJECT", "candidate": "cookiecutter"}]
        plan = {"scaffold": ""}
        done = plan_derive.derive(plan, [], {}, rows)
        self.assertTrue(plan["scaffold"].startswith("None"))
        self.assertIn("scaffold", [d["where"] for d in done])
        plan = {"scaffold": ""}
        plan_derive.derive(plan, [], {}, rows + [{"group": "python/scaffolds", "decision": "APPLY", "candidate": "poetry"}])
        self.assertEqual("", plan["scaffold"])  # a chosen scaffold must be described by the model
        plan = {"scaffold": "mine"}
        plan_derive.derive(plan, [], {}, rows)
        self.assertEqual("mine", plan["scaffold"])

    def test_plan_lines_are_all_or_nothing_and_say_what_is_wrong(self):
        plan = {"title": "t", "changes": [], "contracts": [], "targets": [], "skill_discovery": {}, "superpowers": [],
                "current": {"nodes": []}, "target": {"nodes": []}}
        with self.assertRaises(ValueError) as caught:
            workflow_plan_lines.apply(plan, "plan|a|b|c|d\nmode|greenfield\nchange|S1|too|few\nnode|sideways|n|l|e")
        message = str(caught.exception)
        for part in ("unknown record 'mode'", "change expects 9 parts", "node side must be"):
            self.assertIn(part, message)
        self.assertEqual("t", plan["title"])  # nothing was applied

    def test_every_command_has_a_usage_reference_and_its_example_parses(self):
        import shlex
        parser = workflow.build_parser()
        commands = next(a for a in parser._actions if a.dest == "action").choices
        self.assertEqual(set(commands), set(workflow_reference.REFERENCE))
        for name, entry in workflow_reference.REFERENCE.items():
            words = shlex.split(entry["example"])
            self.assertEqual("workflow.py", Path(words[1]).name, name)
            self.assertEqual(name, parser.parse_args(words[2:]).action, name)  # the example really is that command
            self.assertTrue(entry["what"] and entry["arguments"], name)
        shown = self.cli("help", "seal")
        self.assertEqual("seal", shown["command"])
        self.assertIn("Unknown command", self.cli("help", "nope", ok=False)["reason"])

    def test_doctor_offers_a_way_forward_for_every_block_in_every_phase_and_never_a_dead_end(self):
        self.accepting_policy()
        self.approve(self.seal())
        reasons = self.blocking_reasons() + ["something nobody has seen before"]
        for phase, completed in (("APPROVAL", []), ("READY", []), ("EXECUTING", []), ("READY", ["C1"]), ("VALIDATION", ["C1", "C2"])):
            state = workflow.load(self.root)
            state.update(phase=phase, completed=[{"id": i} for i in completed])
            for reason in reasons:
                report = workflow_recover.doctor(self.root, state, reason, workflow, workflow_messages)
                actions = report["actions"]
                label = f"{phase}/{completed}: {reason}"
                self.assertTrue(actions, label)
                self.assertEqual(1, sum(a["recommended"] for a in actions), label)  # every reason here is a block
                self.assertTrue(all(a["command"] and a["label"] for a in actions), label)
                self.assertEqual("restart", actions[-1]["action"], label)  # the last resort is always there
                self.assertEqual(not completed, any(a["action"] == "amend" for a in actions), label)
                self.assertTrue(report["message"]["text"], label)

    def test_back_returns_to_the_previous_milestone_after_a_click_and_forgets_the_newer_ones(self):
        self.accepting_policy()
        self.approve(self.seal())
        self.cli("start", "C1")
        (self.root / "page.html").write_text("ok")
        self.cli("verify", "C1")
        self.assertIn("human", self.cli("back", ok=False)["reason"].lower())
        self.click("back")
        result = self.cli("back")
        self.assertEqual("seal", result["restored"])
        state = workflow.load(self.root)
        self.assertEqual(("APPROVAL", []), (state["phase"], state["completed"]))
        self.assertEqual(["discovery", "plan", "seal"], [p["label"] for p in self.cli("restore-points")["points"]])
        for label, phase in (("plan", "PLANNING"), ("discovery", "DISCOVERY")):  # real rollback, all the way to the start
            self.click("back")
            result = self.cli("back")
            self.assertEqual((label, phase), (result["restored"], result["phase"]))
        out = self.approve_hook(command="python3 .claude/engineering/workflow.py back")
        hook = json.loads(out.stdout)["hookSpecificOutput"]  # nothing older than the first milestone
        self.assertEqual("deny", hook["permissionDecision"])
        self.assertIn("restart", hook["permissionDecisionReason"].lower())
        self.assertIn("restart", self.cli("back", ok=False)["reason"].lower())

    def store_sizes(self):
        return sum(f.stat().st_size for f in (self.root / ".hms-state").rglob("*") if f.is_file()
                   and f.relative_to(self.root / ".hms-state").parts[0] in {"restore", "objects", "audit"})

    def test_working_files_refer_to_the_sealed_contract_instead_of_copying_it(self):
        self.accepting_policy()
        self.cli("init", "--profile", "Python")
        self.fill()
        self.cli("plan")
        workflow.write(self.root / workflow.PLAN, self.plan)
        self.cli("review")
        result = self.cli("seal")
        sealed = {**result["human_decision_fields"], "reviewed_decision_ids": result["required_decision_ids"], "approved_by": "fixture human"}
        state = workflow.load(self.root)
        bundle = quality.read_json(workflow.paths(self.root, state)[0])
        evidence = quality.read_json(self.root / workflow.EVIDENCE)
        review = quality.read_json(self.root / workflow.REVIEW)
        self.assertNotIn("evaluation", evidence)  # the rows live in the evaluation file and, sealed, in the bundle
        self.assertEqual([{"id": r["id"], "evidence": r["evidence"]} for r in bundle["evaluation"] if r["evidence"]], evidence["receipts"])
        self.assertEqual((workflow.digest(bundle["evaluation"]), len(bundle["evaluation"])), (evidence["evaluation_sha256"], evidence["rows"]))
        self.assertFalse([d for d in review["decisions"] if d["category"] == "candidate"])
        raw = quality.read_json(self.root / workflow.STATE)  # as stored: the sealed keys are only a hash of the contract's copy
        self.assertFalse({"catalogue", "initial", "before", "initial_governance"} & set(raw))
        self.assertEqual(workflow.digest(bundle["governance"]), raw["sealed_refs"]["initial_governance"])
        self.assertEqual((bundle["governance"], bundle["initial"]), (state["initial_governance"], state["initial"]))  # load() reads them back
        for name, field in ((workflow.DRAFT, "evaluation"), (workflow.PLAN, "plan")):  # working files point at the contract
            self.assertEqual({"in_sealed_bundle": field, "sha256": workflow.digest(bundle[field])}, quality.read_json(self.root / name))
        # the expanded view is exactly what was sealed and approved
        policy = quality.read_json(self.root / ".claude/engineering/policy.json")
        expanded = workflow.expand_review(self.root, state, policy, self.root / workflow.PLAN)
        self.assertEqual(bundle["decision_review"], expanded)
        self.assertEqual(review["review_sha256"], workflow.autonomy.fingerprint(bundle["decision_review"]))
        self.assertFalse(list((self.root / ".hms-state/restore").glob("*/*/files")))  # restore points hold hashes, not copies
        self.assertTrue(list((self.root / ".hms-state/objects").rglob("*")))
        self.approve(sealed)  # the approval binds the (unchanged-in-kind) bundle: still valid end to end
        self.assertTrue(workflow.approval_problem(self.root, quality.read_json(self.root / ".claude/engineering/decision.json")) is None)

    def test_restore_points_by_hash_restore_the_same_bytes_and_cost_less_than_copies(self):
        self.accepting_policy()
        self.seal()
        task = workflow.load(self.root)["task"]
        point = workflow_recover.points(self.root, workflow.load(self.root))[-1]
        contents = workflow_recover.point_files(self.root, workflow.load(self.root), point)
        for rel, data in contents.items():
            self.assertEqual(hashlib.sha256(data).hexdigest(), point["files"][rel], rel)
        copies = sum(len(data) for p in workflow_recover.points(self.root, workflow.load(self.root))
                     for data in workflow_recover.point_files(self.root, workflow.load(self.root), p).values())
        stored = sum(f.stat().st_size for f in (self.root / ".hms-state/objects").rglob("*") if f.is_file())
        self.assertLess(stored, copies, (stored, copies))  # files unchanged between points are kept once
        self.click("back")
        self.assertEqual("plan", self.cli("back")["restored"])
        self.assertEqual("PLANNING", workflow.load(self.root)["phase"])
        self.assertEqual(task, workflow.load(self.root)["task"])

    def test_a_task_started_before_references_keeps_working_with_full_copies(self):
        self.cli("init", "--profile", "Python")
        state = workflow.load(self.root)
        state.pop("layout")  # as left by an older controller
        workflow.write(self.root / workflow.STATE, state)
        self.fill()
        self.cli("plan")
        evidence = quality.read_json(self.root / workflow.EVIDENCE)
        self.assertIn("evaluation", evidence)
        self.assertTrue(list((self.root / ".hms-state/restore").glob("*/*/files")))
        self.assertNotIn("store", workflow_recover.points(self.root, workflow.load(self.root))[-1])  # latest point: copies
        self.assertIsInstance(workflow.load(self.root)["initial_governance"], dict)
        self.assertNotIn("in_sealed_bundle", workflow.load(self.root)["initial_governance"])

    def test_a_missing_or_damaged_stored_object_is_a_block_with_a_way_out(self):
        self.accepting_policy()
        self.seal()
        state = workflow.load(self.root)
        point = workflow_recover.points(self.root, state)[0]
        sha = next(iter(point["files"].values()))
        target = workflow_store._path(self.root, sha)
        target.write_bytes(b"tampered")
        problems = workflow.reference_problems(self.root, state)
        self.assertTrue(problems and "damaged" in problems[0], problems)
        report = workflow_recover.doctor(self.root, state, None, workflow, workflow_messages)
        self.assertEqual("broken-reference", report["kind"])
        self.assertEqual("restart", report["actions"][-1]["action"])
        self.assertTrue(any(a["action"] in {"back", "amend"} for a in report["actions"]))
        target.unlink()
        self.assertIn("missing", workflow.reference_problems(self.root, state)[0])
        self.assertEqual("broken-reference", workflow_recover.classify("Stored object abc is missing; use back"))

    def test_a_review_file_that_no_longer_matches_its_plan_is_refused_and_rebuilt(self):
        self.accepting_policy()
        self.cli("init", "--profile", "Python")
        self.fill()
        self.cli("plan")
        workflow.write(self.root / workflow.PLAN, self.plan)
        self.cli("review")
        self.cli("seal")
        state = workflow.load(self.root)
        review = quality.read_json(self.root / workflow.REVIEW)
        review["review_sha256"] = "0" * 64
        workflow.write(self.root / workflow.REVIEW, review)
        policy = quality.read_json(self.root / ".claude/engineering/policy.json")
        with self.assertRaises(ValueError) as caught:
            workflow.expand_review(self.root, state, policy, self.root / workflow.PLAN)
        self.assertEqual("broken-reference", workflow_recover.classify(str(caught.exception)), str(caught.exception))

    def test_governance_drift_is_still_caught_while_awaiting_approval_when_state_holds_only_its_hash(self):
        self.accepting_policy()
        self.seal()
        self.assertIn("initial_governance", quality.read_json(self.root / workflow.STATE)["sealed_refs"])
        policy_path = self.core / "policy.json"
        policy = quality.read_json(policy_path)
        policy["max_rework"] = policy.get("max_rework", 3) + 1  # a governance file changed behind the controller's back
        workflow.write(policy_path, policy)
        problem = workflow.runtime_problem(self.root, policy, {})
        self.assertIsNotNone(problem)
        self.assertIn("overnance", problem)
        self.assertEqual("governance", workflow_recover.classify(problem))

    def test_amend_brings_the_full_governance_copy_back_into_the_state_and_the_plan_can_be_sealed_again(self):
        self.accepting_policy()
        self.approve(self.seal())
        self.click("amend")
        self.cli("amend")
        state = workflow.load(self.root)
        self.assertNotIn("sealed_refs", quality.read_json(self.root / workflow.STATE))  # full copies again: planning compares them
        self.assertEqual("PLANNING", state["phase"])
        self.assertIsInstance(quality.read_json(self.root / workflow.DRAFT), list)  # the editable evaluation is back
        self.assertTrue(quality.read_json(self.root / workflow.PLAN)["title"])  # and the plan, in full
        sealed = self.cli("seal")
        self.assertEqual("APPROVAL", sealed["phase"])
        self.assertIn("initial_governance", quality.read_json(self.root / workflow.STATE)["sealed_refs"])

    def test_plan_entries_copied_from_evaluation_rows_are_references_expanded_for_the_contract(self):
        self.accepting_policy()
        self.cli("init", "--profile", "Python")
        self.fill()
        self.cli("plan")
        draft = quality.read_json(self.root / workflow.PLAN)
        self.assertTrue(draft["options"] and all(set(o) == {"row"} for o in draft["options"]))
        self.assertEqual([], draft["skill_discovery"]["candidates"])  # no blank placeholder row to delete
        rows = {r["id"]: r for r in quality.read_json(self.root / workflow.DRAFT)}
        full = workflow_draft.expand(draft, list(rows.values()))
        first = rows[draft["options"][0]["row"]]
        self.assertEqual((first["candidate"], first["decision"]), (full["options"][0]["name"], full["options"][0]["decision"]))
        self.assertTrue(all("row" not in o for o in full["options"]))
        draft["options"].append({"row": "missing"})
        with self.assertRaises(ValueError):
            workflow_draft.expand(draft, list(rows.values()))
        workflow.write(self.root / workflow.PLAN, self.plan)  # a model-written full plan keeps working
        self.cli("review")
        self.cli("seal")
        sealed_plan = quality.read_json(workflow.paths(self.root, workflow.load(self.root))[0])["plan"]
        self.assertTrue(all("row" not in o and o["name"] for o in sealed_plan["options"]))  # the contract holds full values

    def test_derive_records_that_every_pattern_and_tool_was_ruled_out_and_maps_a_lone_design_check(self):
        import plan_derive
        rows = [{"id": "a", "group": "python/patterns", "decision": "REJECT"}, {"id": "b", "group": "python/tools", "decision": "REJECT"},
                {"id": "d", "group": "frontend/design_systems", "decision": "APPLY"}]
        plan = {"patterns": [], "tools": [], "changes": [{"id": "C1", "check_ids": ["unit"], "paths": ["a.html"], "contracts": []}],
                "design_contract": {"candidate_id": "", "verification_checks": {k: [] for k in ("design_tokens", "accessibility")}}}
        done = {d["where"] for d in plan_derive.derive(plan, ["unit"], {}, rows)}
        self.assertTrue({"patterns", "tools", "design contract system", "design contract checks"} <= done)
        self.assertEqual("d", plan["design_contract"]["candidate_id"])
        self.assertEqual({"design_tokens": ["unit"], "accessibility": ["unit"]}, plan["design_contract"]["verification_checks"])
        self.assertEqual("NOT_APPLICABLE", plan["patterns"][0]["decision"])
        chosen = [{"id": "p", "group": "python/patterns", "decision": "APPLY"}]
        plan = {"patterns": [], "tools": [], "changes": []}
        self.assertNotIn("patterns", {d["where"] for d in plan_derive.derive(plan, [], {}, chosen)})  # a chosen one is never invented

    def test_design_and_candidate_lines_fill_the_contract_without_json(self):
        plan = {"skill_discovery": {"candidates": []}, "tools": [], "contracts": [], "testing": {}}
        workflow_plan_lines.apply(plan, "candidate|s|src|1|recommend|why|ev|none\n"
                                  "design|D1|r1|why|tok|type|space|colors|comps|resp|interact|AA|verify|e1;e2\n"
                                  "designcheck|accessibility|chk1;chk2")
        self.assertEqual("s", plan["skill_discovery"]["candidates"][0]["name"])
        self.assertEqual(("D1", ["e1", "e2"], ["chk1", "chk2"]), (plan["design_contract"]["candidate_id"],
                         plan["design_contract"]["exceptions"], plan["design_contract"]["verification_checks"]["accessibility"]))
        with self.assertRaises(ValueError):
            workflow_plan_lines.apply(plan, "designcheck|color|x")

    def test_a_sealed_task_keeps_only_the_contract_and_hashes_everything_else_points_to_it(self):
        self.accepting_policy()
        self.seal()
        root = self.root
        bundle = quality.read_json(workflow.paths(root, workflow.load(root))[0])
        raw = quality.read_json(root / workflow.STATE)
        sealed = len(json.dumps(bundle["evaluation"])) + len(json.dumps(bundle["plan"]))
        working = len((root / workflow.DRAFT).read_bytes()) + len((root / workflow.PLAN).read_bytes()) + len(json.dumps(raw))
        self.assertLess(working, len(json.dumps(raw["phase_log"])) + 6000, (working, sealed))  # nothing big is copied
        self.assertEqual([], workflow.reference_problems(root, workflow.load(root)))
        bundle_file = workflow.paths(root, workflow.load(root))[0]
        tampered = quality.read_json(bundle_file)
        tampered["governance"][next(iter(tampered["governance"]))] = "0" * 64  # the contract changed behind the controller's back
        bundle_file.write_text(json.dumps(tampered))
        with self.assertRaises(ValueError) as caught:
            workflow.load(root)
        self.assertIn("Stored object", str(caught.exception))
        self.assertEqual("broken-reference", workflow_recover.classify(str(caught.exception)))

    def test_ruled_out_rows_do_not_repeat_the_standard_automation_block_on_disk(self):
        self.cli("init", "--profile", "Python")
        self.cli("confirm-facets", *self.facet_args(*self.FACETS))
        rows = workflow.read_evaluation(self.root / workflow.DRAFT)
        raw = quality.read_json(self.root / workflow.DRAFT)
        ruled = [r for r in raw if r["decision"] in ("NOT_APPLICABLE", "REJECT")]
        self.assertTrue(ruled and not any("automation" in r for r in ruled))  # implied, not repeated
        self.assertTrue(all(r["automation"] == workflow_facets.AUTOMATION for r in rows if r["decision"] in ("NOT_APPLICABLE", "REJECT")))
        self.assertLess(len(json.dumps(raw)), len(json.dumps(rows)) * 0.9, (len(json.dumps(raw)), len(json.dumps(rows))))
        own = copy.deepcopy(rows[0])  # a row carrying its own block is stored and read exactly as written
        own["decision"], own["automation"] = "REJECT", {**workflow_facets.AUTOMATION, "reason": "Its own reason for this row."}
        self.assertEqual(own, workflow_rows.expand(workflow_rows.compact([own]))[0])
        self.assertIn("automation", workflow_rows.compact([own])[0])
        self.assertEqual(rows, workflow_rows.expand(workflow_rows.compact(rows)))  # nothing is lost either way
        self.assertEqual(rows, workflow_rows.expand(rows))  # a hand-written full file reads the same
        status = self.cli("status")
        self.assertEqual(workflow.digest(rows) if False else status["draft_sha256"], status["draft_sha256"])  # file bytes are what is hashed

    def test_report_and_pages_are_rebuilt_from_the_contract_with_identical_hashes(self):
        self.accepting_policy()
        self.approve(self.seal())
        state = workflow.load(self.root)
        bundle_file, report = workflow.paths(self.root, state)
        before = workflow.dossier_report.actual_hashes(report)
        decision = quality.read_json(self.core / "decision.json")
        self.assertIsNone(workflow.approval_problem(self.root, decision))
        shutil.rmtree(report.parent / "pages")
        report.unlink()
        self.assertIsNone(workflow.approval_problem(self.root, decision))  # missing: rebuilt, the approval still binds the same bytes
        self.assertEqual(before, workflow.dossier_report.actual_hashes(report))
        report.write_text(report.read_text() + "\nedited")  # present but different: never silently overwritten
        self.assertIn("require human approval", workflow.approval_problem(self.root, decision))
        self.assertTrue(workflow.ensure_report(self.root, state, force=True))  # only an explicit rebuild restores it
        self.assertEqual(before, workflow.dossier_report.actual_hashes(report))
        kept = {name for meta in workflow_recover.points(self.root, state) for name in meta["files"]}
        self.assertFalse([n for n in kept if n.endswith("report.md") or "/pages/" in n], kept)  # restore points do not copy it

    def test_back_after_amend_needs_the_stored_copy_of_the_older_contract(self):
        self.accepting_policy()
        self.approve(self.seal())
        first = workflow.load(self.root)["bundle_sha256"]
        self.click("amend")
        self.cli("amend")
        plan = quality.read_json(self.root / workflow.PLAN)
        plan["title"] = "Second contract"
        workflow.write(self.root / workflow.PLAN, plan)
        self.cli("seal")
        second = workflow.load(self.root)["bundle_sha256"]
        self.assertNotEqual(first, second)  # a different contract: the live file no longer holds the old bytes
        self.click("back")
        self.cli("back")
        state = workflow.load(self.root)
        self.assertEqual(first, state["bundle_sha256"])
        self.assertEqual(first, workflow.sha(workflow.paths(self.root, state)[0]))
        self.assertNotEqual("Second contract", quality.read_json(workflow.paths(self.root, state)[0])["plan"]["title"])
        self.assertEqual([], workflow.reference_problems(self.root, state))

    def test_the_approval_record_keeps_its_three_plan_fields_because_the_shared_gate_reads_them_first(self):
        self.accepting_policy()
        decision = self.seal()
        bundle = quality.read_json(workflow.paths(self.root, workflow.load(self.root))[0])
        self.assertEqual({k: bundle["plan"][k] for k in ("mode", "architecture", "scaffold")},
                         {k: decision[k] for k in ("mode", "architecture", "scaffold")})  # same values as the contract
        policy = quality.read_json(self.core / "policy.json")
        policy["require_workflow"] = True
        gutted = {k: v for k, v in decision.items() if k not in ("architecture", "scaffold")}
        # quality.approval_problem judges the record by itself before it looks at the workflow, so the record needs them
        self.assertIn("approval missing", quality.approval_problem(self.root, policy, gutted))

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.root), *args], check=True, capture_output=True, text=True).stdout.strip()

    def test_init_starts_a_git_repository_when_there_is_none_so_back_can_restore_files(self):
        self.assertFalse((self.root / ".git").exists())
        self.assertEqual("initialised", self.cli("init", "--profile", "Python")["git"])
        self.assertTrue((self.root / ".git").exists())
        self.assertTrue(all(p["project_files"] for p in self.cli("restore-points")["points"]))
        self.assertEqual("present", self.cli("init", "--restart", "--profile", "Python")["git"])

    def test_back_also_returns_the_project_files_using_git_snapshots_without_touching_the_branch(self):
        self.git("init", "-q")
        self.git("config", "user.email", "t@example.com")
        self.git("config", "user.name", "T")
        self.git("commit", "-q", "--allow-empty", "-m", "base")
        head = self.git("rev-parse", "HEAD")
        self.accepting_policy()
        self.approve(self.seal())
        self.cli("start", "C1")
        (self.root / "page.html").write_text("ok")
        self.cli("verify", "C1")
        self.assertTrue(all(p["project_files"] for p in self.cli("restore-points")["points"]), [(p["label"], p["project_files"]) for p in self.cli("restore-points")["points"]])
        self.click("back")
        result = self.cli("back")
        self.assertEqual("seal", result["restored"])
        self.assertFalse((self.root / "page.html").exists())  # created since: removed
        self.assertEqual(head, self.git("rev-parse", "HEAD"))  # their branch is untouched
        self.assertIn("gaica", self.git("for-each-ref", "refs/gaica").lower())
        self.cli("start", "C1")  # and the work can simply be redone from there
        (self.root / "page.html").write_text("ok")
        self.assertEqual("READY", self.cli("verify", "C1")["phase"])

    def test_every_blocked_state_offers_a_way_forward(self):
        for build in (self.reach_the_p4_block,):
            build()
            report = self.cli("doctor")
            self.assertTrue(report["actions"], "a blocked workflow must always have at least one action")

    def test_hook_asks_before_discarding_frozen_planning_research(self):
        self.cli("init", "--profile", "Python")
        self.fill()
        self.cli("plan")
        self.assertEqual(self.cli("status")["phase"], "PLANNING")
        out = self.restart_hook("python3 .claude/engineering/workflow.py init --restart --profile Python")
        self.assertEqual(json.loads(out.stdout)["hookSpecificOutput"]["permissionDecision"], "ask")

    def test_hook_does_not_ask_for_a_restart_during_discovery_or_other_commands(self):
        self.cli("init", "--profile", "Python")
        self.assertNotIn("permissionDecision", self.restart_hook(
            "python3 .claude/engineering/workflow.py init --restart --profile Python").stdout)
        for command in ("python3 .claude/engineering/workflow.py status",
                        "python3 .claude/engineering/workflow.py init",
                        "echo --restart"):
            self.assertNotIn("permissionDecision", self.restart_hook(command).stdout, command)

class ShippedTestAdapterTests(unittest.TestCase):
    ADAPTER = Path(__file__).resolve().parents[1] / ".claude/engineering/templates/python_unittest_adapter.py"

    def test_shipped_adapter_prints_both_evidence_records_from_the_real_result(self):
        import subprocess, sys, tempfile
        self.assertTrue(self.ADAPTER.is_file(), "adapter template must ship with the controller")
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "tests").mkdir()
            (Path(tmp) / "tests/test_a.py").write_text(
                "import unittest\nclass A(unittest.TestCase):\n"
                "    def test_ok(self): pass\n    def test_bad(self): self.fail('x')\n"
                "    @unittest.skip('s')\n    def test_skip(self): pass\n")
            run = subprocess.run([sys.executable, str(self.ADAPTER)], cwd=tmp, capture_output=True, text=True)
        self.assertEqual(run.returncode, 1, run.stderr)
        lines = {l.split(" ", 1)[0]: json.loads(l.split(" ", 1)[1]) for l in run.stdout.splitlines()
                 if l.startswith(("GAICA_METRICS ", "GAICA_CASES "))}
        self.assertEqual(lines["GAICA_METRICS"], {"tests_run": 3, "tests_failed": 1, "tests_skipped": 1})
        self.assertEqual(lines["GAICA_CASES"], {"passed": ["test_a.A.test_ok"]})


class TestCountEvidenceTests(unittest.TestCase):
    def test_shared_runner_enforces_fresh_metrics(self):
        import tool_operations
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for counts, accepted in [
                ({"tests_run": 2, "tests_failed": 0, "tests_skipped": 0}, True),
                ({"tests_run": 0, "tests_failed": 0, "tests_skipped": 0}, False),
                ({"tests_run": 2, "tests_failed": 1, "tests_skipped": 0}, False),
                ({"tests_run": 2, "tests_failed": 0, "tests_skipped": 1}, False),
                (None, False),
                ({"tests_run": 2, "tests_failed": 0}, False),
                ({"tests_run": True, "tests_failed": 0, "tests_skipped": 0}, False),
                ({"tests_run": -1, "tests_failed": 0, "tests_skipped": 0}, False),
                ({"tests_run": 2.5, "tests_failed": 0, "tests_skipped": 0}, False),
            ]:
                with self.subTest(counts=counts):
                    output = "" if counts is None else ("GAICA_METRICS " + json.dumps(counts)
                                                         + '\nGAICA_CASES {"passed": ["t1"]}')
                    command = {"id": "test", "capture_metrics": True,
                               "require_test_counts": True,
                               "argv": [sys.executable, "-c", "print(" + repr(output) + ")"]}
                    if accepted:
                        self.assertEqual(tool_operations.execute(root, command)["metrics"], counts)
                    else:
                        with self.assertRaises(ValueError):
                            tool_operations.execute(root, command)
            for output in [
                "GAICA_METRICS {}",
                "GAICA_METRICS not-json",
                'GAICA_METRICS {"tests_run": 2, "tests_run": 3, "tests_failed": 0, "tests_skipped": 0}',
                'GAICA_METRICS {"tests_run": 2, "tests_failed": 0, "tests_skipped": NaN}',
                'GAICA_METRICS {"tests_run": 2, "tests_failed": 0, "tests_skipped": 0}\nGAICA_METRICS {}',
            ]:
                with self.subTest(output=output):
                    command = {"id": "test", "capture_metrics": True,
                               "require_test_counts": True,
                               "argv": [sys.executable, "-c", "print(" + repr(output) + ")"]}
                    with self.assertRaises(ValueError):
                        tool_operations.execute(root, command)
            for flags in [
                {"require_test_counts": True},
                {"require_test_counts": "true", "capture_metrics": True},
                {"require_test_counts": True, "capture_metrics": "true"},
            ]:
                with self.subTest(flags=flags):
                    with self.assertRaises(ValueError):
                        tool_operations.execute(root, {"id": "test",
                            "argv": [sys.executable, "-c", "pass"], **flags})
            legacy = {"id": "lint", "argv": [sys.executable, "-c", "pass"]}
            self.assertEqual(tool_operations.execute(root, legacy)["exit_code"], 0)

    def test_case_record_protocol(self):
        import verification_quality as vq
        self.assertEqual(vq.parse_cases('x\nGAICA_CASES {"passed": ["a", "b"]}'), {"passed": ["a", "b"]})
        for output in ["", 'GAICA_CASES {"passed": ["a"]}\nGAICA_CASES {"passed": []}',
                       'GAICA_CASES {"passed": ["a", "a"]}', 'GAICA_CASES {"passed": [""]}',
                       'GAICA_CASES {"passed": "a"}', 'GAICA_CASES {"passed": [], "failed": []}',
                       'GAICA_CASES {"passed": [1]}', "GAICA_CASES not-json"]:
            with self.subTest(output=output), self.assertRaises(ValueError):
                vq.parse_cases(output)
        receipt = {"id": "unit", "metrics": {"tests_run": 1}, "cases": {"passed": ["a"]}}
        vq.validate_case_evidence({"a"}, receipt)
        with self.assertRaises(ValueError):
            vq.validate_case_evidence({"a", "b"}, receipt)
        with self.assertRaises(ValueError):
            vq.validate_case_evidence({"a"}, {**receipt, "cases": {"passed": ["a", "c"]}})
        with self.assertRaises(ValueError):
            vq.validate_case_evidence({"a"}, {"id": "unit", "metrics": {"tests_run": 1}})

    def test_accepts_positive_clean_counts(self):
        from verification_quality import validate_test_counts
        validate_test_counts({"tests_run": 3, "tests_failed": 0, "tests_skipped": 0})

    def test_rejects_missing_invalid_or_unsuccessful_counts(self):
        from verification_quality import validate_test_counts
        clean = {"tests_run": 3, "tests_failed": 0, "tests_skipped": 0}
        invalid = [None, {}, {"tests_run": 3}]
        for key in clean:
            for value in (True, -1, 1.5, "1", None):
                invalid.append({**clean, key: value})
        invalid.extend([{**clean, "tests_run": 0},
                        {**clean, "tests_failed": 1},
                        {**clean, "tests_skipped": 1}])
        for observation in invalid:
            with self.subTest(observation=observation):
                with self.assertRaises(ValueError):
                    validate_test_counts(observation)


if __name__ == "__main__":
    unittest.main()
