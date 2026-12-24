import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".claude" / "engineering"))
from workflow import read_evaluation
from workflow_catalog import EvaluationValidationError


class EvaluationParserTests(unittest.TestCase):
    def parse(self, source):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "evaluation.json"
            path.write_text(source, encoding="utf-8")
            return read_evaluation(path)

    def test_valid(self):
        self.assertEqual(self.parse('[{"reason":"válido"}]'), [{"reason": "válido"}])

    def test_duplicate_nested_key(self):
        with self.assertRaises(EvaluationValidationError) as caught:
            self.parse('[{"argument":{"basis":"A","basis":"B"}}]')
        self.assertEqual(caught.exception.diagnostics[0]["code"], "duplicate_key")

    def test_nonstandard_constants(self):
        for value in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(value=value), self.assertRaises(EvaluationValidationError) as caught:
                self.parse("[" + value + "]")
            self.assertEqual(caught.exception.diagnostics[0]["code"], "invalid_constant")

    def test_syntax_location(self):
        with self.assertRaises(EvaluationValidationError) as caught:
            self.parse('[\n{"reason": }]')
        diagnostic = caught.exception.diagnostics[0]
        self.assertEqual(diagnostic["code"], "invalid_json")
        self.assertEqual(diagnostic["line"], 2)
        self.assertGreater(diagnostic["column"], 0)
