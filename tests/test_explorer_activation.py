"""The GEX map is a derived view, not a second architecture model."""
import copy
import unittest
from tools.build_explorer_activation import build, OUTPUT, project_activation
from tools.build_gde_atlas import build_model, read_json, SOURCE


class ExplorerActivationTests(unittest.TestCase):
    def test_map_matches_canonical_projection(self):
        self.assertEqual(read_json(OUTPUT), build())

    def test_every_step_resolves_to_existing_overview_member(self):
        projected = build()
        scenarios = read_json(SOURCE / "explorer-scenarios.json")["scenarios"]
        members = {member["id"] for group in projected["groups"] for member in group["members"]}
        for scenario in scenarios:
            with self.subTest(scenario=scenario["id"]):
                mapping = projected["scenarios"][scenario["id"]]
                self.assertEqual(set(mapping), {step["id"] for step in scenario["steps"]})
                self.assertTrue(set(mapping.values()) <= members)

    def test_unknown_component_rejected(self):
        canonical = build_model(read_json(SOURCE/"atlas.json"), read_json(SOURCE/"gde-layout.json"))
        source = copy.deepcopy(read_json(SOURCE/"explorer-scenarios.json"))
        source["scenarios"][0]["steps"][0]["component"] = "unrecognized-component"
        with self.assertRaises(ValueError):
            project_activation(canonical, source)


if __name__ == "__main__":
    unittest.main()
