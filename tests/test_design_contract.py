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


if __name__ == "__main__":
    unittest.main()
