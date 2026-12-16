"""Regression tests for final visual execution receipts."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".claude" / "engineering"))
from design_contract import CHECK_CATEGORIES
from workflow_catalog import digest
from visual_evidence import validate_receipts


class VisualEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.inventory = {"src/app.js": "example"}
        self.plan = {"design_contract": {"verification_checks": {
            category: [category] for category in CHECK_CATEGORIES}}}
        self.receipts = [{"id": category, "exit_code": 0,
                          "inventory_sha256": digest(self.inventory)}
                         for category in CHECK_CATEGORIES]

    def test_valid(self):
        validate_receipts(self.plan, self.receipts, self.inventory)

    def test_missing(self):
        with self.assertRaises(ValueError):
            validate_receipts(self.plan, self.receipts[:-1], self.inventory)

    def test_stale(self):
        with self.assertRaises(ValueError):
            validate_receipts(self.plan, self.receipts, {"src/app.js": "changed"})

    def test_failed(self):
        self.receipts[0]["exit_code"] = 1
        with self.assertRaises(ValueError):
            validate_receipts(self.plan, self.receipts, self.inventory)

    def test_boolean_exit_code_rejected(self):
        self.receipts[0]["exit_code"] = False
        with self.assertRaises(ValueError):
            validate_receipts(self.plan, self.receipts, self.inventory)

    def test_non_frontend(self):
        validate_receipts({}, [], {})


if __name__ == "__main__":
    unittest.main()
