"""Model-independent decision policy acceptance tests."""
import json
from pathlib import Path
import sys
import unittest

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT / ".claude/engineering"))
import autonomy


class AutonomyTests(unittest.TestCase):
    def config(self, mode, overrides=None):
        return autonomy.configuration({"autonomy": {"mode": mode, "overrides": overrides or {}}})

    SMALL = {"ui": "no", "persistence": "no", "network_api": "no", "async_events": "no", "multi_service": "no"}

    def adaptive(self, facets, intent=None):
        return autonomy.configuration({"autonomy": {"mode": "adaptive", "overrides": {}}}, facets, intent)

    def test_a_complex_declared_task_is_never_light_even_when_every_facet_is_no(self):
        for intent in ("architecture", "migration", "complex_refactor", "complex_feature"):
            self.assertEqual("critical", self.adaptive(self.SMALL, intent)["mode"], intent)
        for intent in (None, "unspecified", "local_fix", "small_feature", "review"):
            self.assertEqual("automatic", self.adaptive(self.SMALL, intent)["mode"], intent)

    def test_the_meter_gives_one_tier_with_plain_reasons(self):
        import workflow_complexity as meter
        self.assertEqual("light", meter.assess("local_fix", self.SMALL)["tier"])
        self.assertEqual("standard", meter.assess(None, {**self.SMALL, "ui": "yes"})["tier"])
        self.assertEqual("standard", meter.assess("local_fix", {"ui": "no"})["tier"])
        self.assertEqual("large", meter.assess(None, {**self.SMALL, "ui": "yes", "persistence": "yes"})["tier"])
        large = meter.assess("migration", self.SMALL)
        self.assertEqual("large", large["tier"])
        self.assertIn("migration", large["reasons"][0])

    def test_adaptive_mode_scales_review_to_the_declared_size_of_the_project(self):
        small = self.adaptive(self.SMALL)
        self.assertEqual(("automatic", "adaptive"), (small["mode"], small["configured_mode"]))
        self.assertEqual("delegate", small["effective"]["architecture"])
        for facets in (None, {}, {**self.SMALL, "ui": "yes"}, {k: v for k, v in self.SMALL.items() if k != "ui"}):
            config = self.adaptive(facets)
            self.assertEqual("critical", config["mode"], facets)
            self.assertEqual("ask", config["effective"]["architecture"], facets)

    def test_adaptive_mode_never_delegates_hard_categories_or_the_final_approval(self):
        small = self.adaptive(self.SMALL)
        for key in autonomy.HARD:
            self.assertEqual("ask", small["effective"][key], key)
        self.assertTrue(small["final_sealed_approval_required"])

    def test_fixed_modes_ignore_facets_and_keep_their_shape(self):
        config = autonomy.configuration({"autonomy": {"mode": "critical", "overrides": {}}}, self.SMALL)
        self.assertEqual("critical", config["mode"])
        self.assertNotIn("configured_mode", config)

    def test_modes_and_non_delegable_categories(self):
        auto, critical, all_ = (self.config(mode) for mode in autonomy.MODES)
        self.assertEqual(auto["effective"]["architecture"], "delegate")
        self.assertEqual(critical["effective"]["architecture"], "ask")
        self.assertEqual(critical["effective"]["candidate"], "delegate")
        self.assertTrue(all(v == "ask" for v in all_["effective"].values()))
        for config in (auto, critical, all_):
            self.assertTrue(config["final_sealed_approval_required"])
            self.assertTrue(all(config["effective"][key] == "ask" for key in autonomy.HARD))
        self.assertEqual(self.config("automatic", {"candidate": "ask"})["effective"]["candidate"], "ask")
        self.assertEqual(self.config("critical", {"architecture": "delegate"})["effective"]["architecture"], "delegate")
        for key in autonomy.HARD:
            with self.assertRaises(ValueError):
                self.config("automatic", {key: "delegate"})
        with self.assertRaises(ValueError):
            self.config("automatic", {"made_up": "ask"})
        self.assertIsNone(autonomy.configuration({}))

    def test_risk_escalation_is_not_overridable(self):
        base = {"id": "C1", "risk": "low", "method": "manual", "impacts": []}
        self.assertEqual(autonomy.change_category(base), "low_risk")
        self.assertEqual(autonomy.change_category({**base, "risk": "high"}), "high_risk")
        self.assertEqual(autonomy.change_category({**base, "method": "provision"}), "external_install")
        self.assertEqual(autonomy.change_category({**base, "method": "migration"}), "migration")
        self.assertEqual(autonomy.change_category({**base, "impacts": ["data_loss"]}), "sensitive_impact")
        self.assertEqual(autonomy.change_category({**base, "impacts": ["unknown"]}), "unknown_impact")
        self.assertEqual(autonomy.change_category({k: v for k, v in base.items() if k != "impacts"}), "unknown_impact")
        with self.assertRaises(ValueError):
            autonomy.change_category({**base, "impacts": ["invented"]})

    def test_all_mode_has_all_candidate_rows_and_stable_review(self):
        plan = json.loads((KIT / "examples/preimplementation-plan.json").read_text())
        rows = [{"id": "one", "group": "architecture", "candidate": "MVC", "decision": "REJECT",
                 "source": "fixture", "reason": "Not needed", "argument": {"conclusion": "Alternative"},
                 "automation": {"decision": "NOT_APPLICABLE"}}]
        policy = {"autonomy": {"mode": "all", "overrides": {}}}
        ledger = autonomy.build(plan, rows, policy)
        self.assertIn("candidate:one", ledger["required_ids"])
        self.assertEqual(len(ledger["required_ids"]), len(ledger["decisions"]))
        self.assertEqual(autonomy.fingerprint(ledger), autonomy.fingerprint(autonomy.build(plan, rows, policy)))
        self.assertEqual(autonomy.approval_fields(ledger)["reviewed_decision_ids"], [])


    def critical_ledger(self, rows, **plan_updates):
        plan = json.loads((KIT / "examples/preimplementation-plan.json").read_text())
        plan.update(plan_updates)
        return autonomy.build(plan, rows, {"autonomy": {"mode": "critical", "overrides": {}}})

    @staticmethod
    def row(identity, candidate, decision, group="architecture"):
        return {"id": identity, "group": group, "candidate": candidate, "decision": decision,
                "source": "fixture", "reason": "Fixture", "argument": {"conclusion": "Fixture"},
                "automation": {"decision": "NOT_APPLICABLE"}}

    def option(self, name, decision):
        return {"name": name, "evidence": "fixture", "tradeoff": "fixture", "decision": decision}

    def test_option_matching_candidate_label_and_decision_collapses(self):
        # GAICA-001: 11/11 plan options duplicated candidate rows, all escalated.
        ledger = self.critical_ledger([self.row("lay", "Layered", "APPLY")],
                                      options=[self.option("Layered", "APPLY")])
        ids = [d["id"] for d in ledger["decisions"]]
        self.assertFalse([i for i in ids if i.startswith("options:")])
        candidate = next(d for d in ledger["decisions"] if d["id"] == "candidate:lay")
        self.assertEqual(candidate["covers"], ["options:1"])
        self.assertEqual(len(ledger["required_ids"]), len(set(ledger["required_ids"])))

    def test_option_with_conflicting_or_ambiguous_match_stays_separate(self):
        ledger = self.critical_ledger([self.row("lay", "Layered", "APPLY")],
                                      options=[self.option("Layered", "EVALUATE")])
        self.assertIn("options:1", [d["id"] for d in ledger["decisions"]])
        twice = [self.row("a", "Layered", "APPLY"), self.row("b", "Layered", "APPLY", "discovered/architecture")]
        ledger = self.critical_ledger(twice, options=[self.option("Layered", "APPLY")])
        self.assertIn("options:1", [d["id"] for d in ledger["decisions"]])

    def test_plan_architecture_folds_into_matching_reviewed_candidate(self):
        ledger = self.critical_ledger([self.row("lay", "Layered", "APPLY")],
                                      architecture="Layered: domain, service and CLI layers")
        self.assertNotIn("plan:architecture", ledger["required_ids"])
        candidate = next(d for d in ledger["decisions"] if d["id"] == "candidate:lay")
        self.assertIn("plan:architecture", candidate["covers"])
        self.assertEqual(candidate["evidence"]["plan_architecture"], "Layered: domain, service and CLI layers")
        # A delegated (non-selected) candidate cannot absorb a reviewed plan field.
        ledger = self.critical_ledger([self.row("lay", "Layered", "REJECT")],
                                      architecture="Layered: domain, service and CLI layers")
        self.assertIn("plan:architecture", ledger["required_ids"])

    def test_plan_architecture_never_folds_into_a_non_selected_candidate_in_any_mode(self):
        # Review defect: in mode `all` the owner check no longer masks a REJECT/N/A/DEFER candidate.
        plan = json.loads((KIT / "examples/preimplementation-plan.json").read_text())
        plan["architecture"] = "Layered: domain, service and CLI layers"
        for mode in ("all", "critical"):
            for decision in ("REJECT", "NOT_APPLICABLE", "DEFER"):
                ledger = autonomy.build(plan, [self.row("lay", "Layered", decision)],
                                        {"autonomy": {"mode": mode, "overrides": {}}})
                ids = [d["id"] for d in ledger["decisions"]]
                self.assertIn("plan:architecture", ids, (mode, decision))
                candidate = next(d for d in ledger["decisions"] if d["id"] == "candidate:lay")
                self.assertNotIn("plan:architecture", candidate.get("covers", []), (mode, decision))
        ledger = autonomy.build(plan, [self.row("lay", "Layered", "EVALUATE")],
                                {"autonomy": {"mode": "all", "overrides": {}}})
        self.assertNotIn("plan:architecture", [d["id"] for d in ledger["decisions"]])

    def test_rejected_or_na_option_is_delegated(self):
        options = [self.option(n, d) for n, d in (("A", "NOT_APPLICABLE"), ("B", "REJECT"), ("C", "DEFER"),
                                                  ("D", "APPLY"), ("E", "EVALUATE"))]
        ledger = self.critical_ledger([], options=options)
        owners = {d["label"]: d["owner"] for d in ledger["decisions"] if d["id"].startswith("options:")}
        self.assertEqual(owners, {"A": "AGENT_DELEGATED", "B": "AGENT_DELEGATED", "C": "AGENT_DELEGATED",
                                  "D": "HUMAN_REVIEW", "E": "HUMAN_REVIEW"})

    def test_hard_and_critical_rows_survive_collapse(self):
        rows = [self.row("lay", "Layered", "APPLY"),
                self.row("sec", "Guardrails", "APPLY", "agent/security")]
        ledger = self.critical_ledger(rows, options=[self.option("Layered", "APPLY")],
                                      architecture="Layered: layers")
        required = set(ledger["required_ids"])
        for identity in ("plan:goal", "plan:constraints", "plan:unknowns", "candidate:sec", "candidate:lay"):
            self.assertIn(identity, required)
        categories = {d["category"] for d in ledger["decisions"] if d["owner"] == "HUMAN_REVIEW"}
        self.assertTrue({"contract", "security_candidate"} <= categories)
        self.assertEqual(autonomy.fingerprint(ledger), autonomy.fingerprint(self.critical_ledger(
            rows, options=[self.option("Layered", "APPLY")], architecture="Layered: layers")))

if __name__ == "__main__":
    unittest.main()
