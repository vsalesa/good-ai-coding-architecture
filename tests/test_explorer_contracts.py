import copy
import json
import unittest

from tools.validate_explorer_contracts import SOURCE, validate


class ExplorerContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = json.loads((SOURCE / "explorer-contracts.json").read_text(encoding="utf-8"))
        cls.scenarios = json.loads((SOURCE / "explorer-scenarios.json").read_text(encoding="utf-8"))

    def test_contract_catalogue(self):
        validate(self.model, self.scenarios)

    def test_invalid_pattern(self):
        for key, value in (("contract_refs", ["invented"]), ("execution", "magic"), ("selection", "human")):
            with self.subTest(key=key):
                model = copy.deepcopy(self.model)
                model["patterns"]["route"][key] = value
                with self.assertRaises(ValueError):
                    validate(model, self.scenarios)

    def test_missing_or_invalid_binding(self):
        for key,value in (("next", "missing"), ("failure_target", "missing"), ("pattern", "missing")):
            with self.subTest(key=key):
                model = copy.deepcopy(self.model)
                model["transitions"]["first-web"]["route"][key] = value
                with self.assertRaises(ValueError):
                    validate(model, self.scenarios)
        model = copy.deepcopy(self.model)
        del model["transitions"]["first-web"]["route"]
        with self.assertRaises(ValueError):
            validate(model, self.scenarios)

    def test_invalid_evidence(self):
        for key,value in (("path", "../outside.py"), ("line", 999999), ("symbol", "invented")):
            with self.subTest(key=key):
                model = copy.deepcopy(self.model)
                model["contracts"]["init"]["evidence"][0][key] = value
                with self.assertRaises(ValueError):
                    validate(model, self.scenarios)

if __name__ == "__main__":
    unittest.main()
