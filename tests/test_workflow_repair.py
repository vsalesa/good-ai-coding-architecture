import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".claude" / "engineering"))
from workflow_repair import repair


class RepairTests(unittest.TestCase):
    def setUp(self):
        self.rows = [{"id": "a", "reason": "", "source": "valid"}]
        self.errors = [{"path": "/0/reason"}]
        self.patch = {"op": "replace", "path": "/0/reason", "value": "fixed"}

    def validate(self, rows):
        if not rows[0]["reason"]:
            raise ValueError("Missing reason")

    def test_preserves_original_and_valid_fields(self):
        result = repair(self.rows, self.errors, [self.patch], validate=self.validate)
        self.assertEqual(result, [{"id": "a", "reason": "fixed", "source": "valid"}])
        self.assertEqual(self.rows[0]["reason"], "")

    def test_rejects_identity_even_if_diagnosed(self):
        with self.assertRaises(ValueError):
            repair(self.rows, [{"path": "/0/id"}], [{**self.patch, "path": "/0/id"}], validate=self.validate)

    def test_rejects_undiagnosed_field(self):
        with self.assertRaises(ValueError):
            repair(self.rows, self.errors, [{**self.patch, "path": "/0/source"}], validate=self.validate)

    def test_rejects_duplicate_patch(self):
        with self.assertRaises(ValueError):
            repair(self.rows, self.errors, [self.patch, self.patch], validate=self.validate)

    def test_rejects_invalid_result(self):
        with self.assertRaises(ValueError):
            repair(self.rows, self.errors, [{**self.patch, "value": ""}], validate=self.validate)

    def test_enforces_budget(self):
        with self.assertRaises(ValueError):
            repair(self.rows, self.errors, [self.patch], validate=self.validate, max_patches=0)
