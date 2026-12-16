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


if __name__ == "__main__":
    unittest.main()
