import copy
import json
import unittest
from tools.validate_explorer import SOURCE, validate


class GuidedExplorerTests(unittest.TestCase):
    def setUp(self):
        self.model = json.loads((SOURCE / "explorer-scenarios.json").read_text(encoding="utf-8"))
        self.components = json.loads((SOURCE / "gde-component-examples.json").read_text(encoding="utf-8"))

    def test_canonical_scenarios(self):
        validate(self.model, self.components)

    def test_referenced_skills_exist(self):
        skill_root = SOURCE.parents[2] / ".claude" / "skills"
        for scenario in self.model["scenarios"]:
            for name in scenario["usage"]["skills"]:
                with self.subTest(scenario=scenario["id"], skill=name):
                    self.assertTrue((skill_root / name / "SKILL.md").is_file(), name)

    def test_invalid_steps(self):
        for field, value in (("component", "unknown"), ("kind", "unknown"),
                             ("next", "unknown"), ("next", "route"),
                             ("expected", ""), ("next", None)):
            with self.subTest(field=field, value=value):
                model = copy.deepcopy(self.model)
                model["scenarios"][0]["steps"][0][field] = value
                with self.assertRaises(ValueError):
                    validate(model, self.components)

    def test_invalid_contract_and_recovery(self):
        for field, key, value in (
            ("contract", "type", "reviewed-command"),
            ("contract", "required_result", "unreviewed"),
            ("on_failure", "outcome", "success"),
            ("on_failure", "resume_at", "gate"),
        ):
            with self.subTest(field=field, key=key):
                model = copy.deepcopy(self.model)
                model["scenarios"][0]["steps"][0][field][key] = value
                with self.assertRaises(ValueError):
                    validate(model, self.components)


if __name__ == "__main__":
    unittest.main()
