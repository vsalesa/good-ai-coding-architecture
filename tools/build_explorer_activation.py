"""Derive the GEX activation map from canonical GDE components and layers."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.build_gde_atlas import build_model, read_json, SOURCE

OUTPUT = SOURCE / "explorer-activation.json"


def project_activation(atlas_model, explorer):
    nodes = {node["id"]: node for node in atlas_model["components"]}
    root = nodes[atlas_model["root"]]
    groups = []
    top = {}
    for layer in root["layers"]:
        members = []
        for component_id in layer["members"]:
            if component_id in top:
                raise ValueError(f"Duplicate overview member: {component_id}")
            top[component_id] = layer["id"]
            members.append({"id": component_id, "name": nodes[component_id]["name"]})
        groups.append({"id": layer["id"], "name": layer["name"], "members": members})

    def overview_member(component_id):
        seen = set()
        current = component_id
        while current not in top:
            if current in seen or current not in nodes or nodes[current]["parent"] is None:
                raise ValueError(f"No overview member for {component_id}")
            seen.add(current)
            current = nodes[current]["parent"]
        return current

    scenarios = {}
    for scenario in explorer["scenarios"]:
        scenarios[scenario["id"]] = {
            step["id"]: overview_member(step["component"])
            for step in scenario["steps"]
        }
    return {"version": 1, "source": "canonical GDE overview layers",
            "groups": groups, "scenarios": scenarios}


def build():
    canonical = build_model(read_json(SOURCE / "atlas.json"), read_json(SOURCE / "gde-layout.json"))
    return project_activation(canonical, read_json(SOURCE / "explorer-scenarios.json"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    expected = json.dumps(build(), ensure_ascii=False, indent=2) + "\n"
    if args.check:
        if OUTPUT.read_text(encoding="utf-8") != expected:
            raise SystemExit("GEX activation map stale: regenerate with tools/build_explorer_activation.py")
    else:
        OUTPUT.write_text(expected, encoding="utf-8")


if __name__ == "__main__":
    main()
