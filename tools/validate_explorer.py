"""Validate guided explorer scenarios against canonical atlas component IDs."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs/architecture/source"


def validate(model, components):
    if model.get("version") != 1:
        raise ValueError("Unsupported explorer model version")
    scenarios = model["scenarios"]
    if not scenarios:
        raise ValueError("No scenarios")
    seen = set()
    for scenario in scenarios:
        sid = scenario["id"]
        if sid in seen:
            raise ValueError("Duplicate scenario: " + sid)
        seen.add(sid)
        steps = scenario["steps"]
        by_id = {step["id"]: step for step in steps}
        if len(by_id) != len(steps):
            raise ValueError("Duplicate step in " + sid)
        for step in steps:
            if step["component"] not in components:
                raise ValueError("Unknown atlas component: " + step["component"])
            if step["kind"] not in {"deterministic", "non-deterministic", "human"}:
                raise ValueError("Unknown transition kind")
            contract = step["contract"]
            expected_type = {"deterministic": "reviewed-command",
                             "non-deterministic": "agent-output",
                             "human": "human-decision"}[step["kind"]]
            if contract.get("type") != expected_type or contract.get("required_result") != step["expected"]:
                raise ValueError("Invalid transition contract")
            failure = step["on_failure"]
            if failure != {"outcome": "blocked", "resume_at": step["id"], "condition": step["failure"]}:
                raise ValueError("Invalid blocked transition")
            for key in ("title", "action", "expected", "failure"):
                if not isinstance(step[key], str) or not step[key].strip():
                    raise ValueError("Missing step field: " + key)
            if not isinstance(step["files"], list) or any(
                not isinstance(path, str) or not path.strip() for path in step["files"]
            ):
                raise ValueError("Invalid files")
        current = scenario["entry"]
        visited = set()
        while current is not None:
            if current not in by_id or current in visited:
                raise ValueError("Invalid or cyclic transition: " + str(current))
            visited.add(current)
            current = by_id[current]["next"]
        if visited != set(by_id):
            raise ValueError("Unreachable steps in " + sid)


def main():
    model = json.loads((SOURCE / "explorer-scenarios.json").read_text(encoding="utf-8"))
    components = json.loads((SOURCE / "gde-component-examples.json").read_text(encoding="utf-8"))
    validate(model, components)
    print("Explorer scenarios validated")


if __name__ == "__main__":
    main()
