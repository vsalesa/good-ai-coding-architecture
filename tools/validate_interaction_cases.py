"""Validate the renderer-independent beginner interaction catalog."""
import json
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "docs/architecture/source"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate(model, scenario_ids):
    require(model.get("version") == 1, "Unsupported catalog version")
    cases = model["cases"]
    require(bool(cases), "Empty catalog")
    ids = set()
    for case in cases:
        cid = case["id"]
        require(cid not in ids, "Duplicate case: " + cid)
        ids.add(cid)
        for key in ("id", "title", "prompt"):
            require(isinstance(case[key], str) and bool(case[key].strip()), "Empty " + key)
        interaction = case["interaction"]
        require(interaction["id"] == cid + "-clarify", "Invalid interaction ID")
        require(interaction["type"] == "single-choice", "Invalid interaction type")
        require(interaction["authorization"] == "none", "Interaction cannot authorize execution")
        require(interaction["response"] == {"type": "option-id"}, "Invalid response contract")
        options = interaction["options"]
        option_ids = [option["id"] for option in options]
        require(len(options) >= 3 and len(set(option_ids)) == len(options), "Invalid options")
        require(option_ids.count("recommend") == 1, "Missing recommendation option")
        for option in options:
            for key in ("id", "label", "icon", "intent"):
                require(isinstance(option[key], str) and bool(option[key].strip()), "Empty option field")
        require(isinstance(interaction["question"], str) and bool(interaction["question"].strip()), "Empty question")
        recommendation = interaction["recommendation"]
        require(recommendation["option_id"] in set(option_ids) - {"recommend"}, "Invalid recommended option")
        require(isinstance(recommendation["reason"], str) and bool(recommendation["reason"].strip()), "Missing recommendation reason")
        require(case["runtime"] == {"status": "not-bound", "requires_live_policy": True}, "Unexpected runtime binding")
        simulation = case["simulation"]
        require(simulation["status"] == "illustrative", "Simulation must be illustrative")
        require(simulation["scenario_ref"] is None or simulation["scenario_ref"] in scenario_ids, "Unknown scenario")
        walkthrough = case["walkthrough"]
        require(walkthrough["status"] == "illustrative", "Invalid walkthrough status")
        for key in ("prepare", "agent", "check", "if_blocked", "approval"):
            require(isinstance(walkthrough[key], str) and bool(walkthrough[key].strip()), "Empty walkthrough field")


def main():
    model = json.loads((SOURCE / "interaction-use-cases.json").read_text(encoding="utf-8"))
    scenarios = json.loads((SOURCE / "explorer-scenarios.json").read_text(encoding="utf-8"))
    validate(model, {s["id"] for s in scenarios["scenarios"]})
    print("Interaction catalog validated")


if __name__ == "__main__":
    main()
