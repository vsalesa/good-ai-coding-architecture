"""Regression tests for the frontend planning gate."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".claude" / "engineering"))
import design_contract


class DesignContractTests(unittest.TestCase):
    def setUp(self):
        self.rows = [{"group": "frontend/design_systems", "id": "material", "decision": "APPLY"}]
        self.contract = {"candidate_id": "material",
                         **{key: "Documented " + key for key in design_contract.FIELDS},
                         "exceptions": []}

    def test_non_frontend_unchanged(self):
        design_contract.validate({}, [])

    def test_missing_contract_blocks(self):
        with self.assertRaises(ValueError):
            design_contract.validate({}, self.rows)

    def test_valid_contract(self):
        design_contract.validate({"design_contract": self.contract}, self.rows)

    def test_rejected_candidate_blocks(self):
        self.rows[0]["decision"] = "REJECT"
        with self.assertRaises(ValueError):
            design_contract.validate({"design_contract": self.contract}, self.rows)

    def test_unknown_candidate_blocks(self):
        self.contract["candidate_id"] = "unknown"
        with self.assertRaises(ValueError):
            design_contract.validate({"design_contract": self.contract}, self.rows)

    def test_missing_fields_block(self):
        for key in design_contract.FIELDS:
            with self.subTest(key=key), self.assertRaises(ValueError):
                design_contract.validate({"design_contract": {**self.contract, key: ""}}, self.rows)

    def test_invalid_exceptions_block(self):
        with self.assertRaises(ValueError):
            design_contract.validate({"design_contract": {**self.contract, "exceptions": "none"}}, self.rows)

    def test_discovered_system_supported(self):
        self.rows[0]["group"] = "discovered/design_systems"
        design_contract.validate({"design_contract": self.contract}, self.rows)


class DesignCheckTests(unittest.TestCase):
    def setUp(self):
        self.ids = list(design_contract.CHECK_CATEGORIES)
        self.policy = {"commands": [{"id": key} for key in self.ids]}
        self.plan = {"design_contract": {"verification_checks": {key: [key] for key in self.ids}},
                     "changes": [{"check_ids": self.ids.copy()}]}

    def test_all_categories_scheduled(self):
        design_contract.validate_checks(self.plan, self.policy)

    def test_missing_category(self):
        del self.plan["design_contract"]["verification_checks"]["accessibility"]
        with self.assertRaises(ValueError):
            design_contract.validate_checks(self.plan, self.policy)

    def test_unapproved_check(self):
        self.policy["commands"].pop()
        with self.assertRaises(ValueError):
            design_contract.validate_checks(self.plan, self.policy)

    def test_unscheduled_check(self):
        self.plan["changes"][0]["check_ids"].pop()
        with self.assertRaises(ValueError):
            design_contract.validate_checks(self.plan, self.policy)

    def test_empty_check_list(self):
        self.plan["design_contract"]["verification_checks"]["interaction"] = []
        with self.assertRaises(ValueError):
            design_contract.validate_checks(self.plan, self.policy)

    def test_quantitative_contract(self):
        for row in self.policy["commands"]:
            row["capture_metrics"] = True
        rules = [{"id": "violations", "operator": "max", "threshold": 0}]
        criteria = {key: {key: rules} for key in self.ids}
        self.plan["design_contract"]["metric_criteria"] = criteria
        design_contract.validate_checks(self.plan, self.policy)
        self.policy["commands"][0]["capture_metrics"] = False
        with self.assertRaises(ValueError):
            design_contract.validate_checks(self.plan, self.policy)
        self.policy["commands"][0]["capture_metrics"] = True
        criteria[self.ids[0]] = {self.ids[1]: rules}
        with self.assertRaises(ValueError):
            design_contract.validate_checks(self.plan, self.policy)
        del criteria[self.ids[0]]
        with self.assertRaises(ValueError):
            design_contract.validate_checks(self.plan, self.policy)

    def test_non_frontend(self):
        design_contract.validate_checks({}, {})


if __name__ == "__main__":
    unittest.main()
