import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".claude" / "engineering"))
from verification_quality import evaluate


class MetricTests(unittest.TestCase):
    def setUp(self):
        self.criteria = [{"id": "violations", "operator": "max", "threshold": 0},
                         {"id": "coverage", "operator": "min", "threshold": 95}]

    def test_boundary(self):
        self.assertEqual(evaluate(self.criteria, {"violations": 0, "coverage": 95}),
                         {"violations": True, "coverage": True})

    def test_failed_threshold(self):
        self.assertEqual(evaluate(self.criteria, {"violations": 1, "coverage": 94}),
                         {"violations": False, "coverage": False})

    def test_invalid_observations(self):
        for value in (True, None, "95", float("nan"), float("inf")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                evaluate(self.criteria, {"violations": 0, "coverage": value})

    def test_missing_and_extra(self):
        for values in ({"violations": 0}, {"violations": 0, "coverage": 95, "extra": 1}):
            with self.assertRaises(ValueError):
                evaluate(self.criteria, values)

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            evaluate(self.criteria + self.criteria, {"violations": 0, "coverage": 95})

    def test_invalid_criterion(self):
        for criterion in ({"id": "x", "operator": "unknown", "threshold": 0},
                          {"id": "x", "operator": "max", "threshold": True}):
            with self.assertRaises(ValueError):
                evaluate([criterion], {"x": 0})
