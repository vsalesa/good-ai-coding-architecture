import copy
import json
import unittest
from tools.validate_interaction_cases import SOURCE, validate


class InteractionCasesTests(unittest.TestCase):
    def setUp(self):
        self.model = json.loads((SOURCE / "interaction-use-cases.json").read_text(encoding="utf-8"))
        scenarios = json.loads((SOURCE / "explorer-scenarios.json").read_text(encoding="utf-8"))
        self.ids = {scenario["id"] for scenario in scenarios["scenarios"]}

    def test_catalog(self):
        validate(self.model, self.ids)
        self.assertGreaterEqual(len(self.model["cases"]), 20)

    def test_every_example_has_its_own_linked_technical_scenario(self):
        refs = [case["simulation"]["scenario_ref"] for case in self.model["cases"]]
        self.assertNotIn(None, refs)
        self.assertEqual(len(refs), len(set(refs)))
        self.assertEqual(set(refs), self.ids)

    def test_duplicate_case(self):
        self.model["cases"].append(copy.deepcopy(self.model["cases"][0]))
        with self.assertRaises(ValueError):
            validate(self.model, self.ids)

    def test_simulation_cannot_authorize(self):
        self.model["cases"][0]["interaction"]["authorization"] = "approved"
        with self.assertRaises(ValueError):
            validate(self.model, self.ids)

    def test_unknown_scenario(self):
        self.model["cases"][0]["simulation"]["scenario_ref"] = "missing"
        with self.assertRaises(ValueError):
            validate(self.model, self.ids)

    def test_missing_recommendation(self):
        self.model["cases"][0]["interaction"]["options"][-1]["id"] = "other"
        with self.assertRaises(ValueError):
            validate(self.model, self.ids)

    def test_invalid_recommendation(self):
        for option in ("recommend", "missing"):
            with self.subTest(option=option):
                model = copy.deepcopy(self.model)
                model["cases"][0]["interaction"]["recommendation"]["option_id"] = option
                with self.assertRaises(ValueError):
                    validate(model, self.ids)

    def test_blank_recommendation_reason(self):
        self.model["cases"][0]["interaction"]["recommendation"]["reason"] = " "
        with self.assertRaises(ValueError):
            validate(self.model, self.ids)

    def test_runtime_binding_rejected(self):
        self.model["cases"][0]["runtime"]["status"] = "bound"
        with self.assertRaises(ValueError):
            validate(self.model, self.ids)


if __name__ == "__main__":
    unittest.main()
