"""Validate the educational contract catalogue and its pinned evidence references."""
import ast
import json
import re
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs/architecture/source"
KINDS = {"deterministic", "non-deterministic", "hybrid", "unknown"}
STATUSES = {"implemented", "conditional-host", "not-enforced", "not-verified-for-example"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def validate(model, scenarios, root=ROOT):
    require(model.get("version") == 1, "Unsupported contract catalogue")
    require(bool(re.fullmatch(r"[a-f0-9]{40}", model.get("evidence_revision", ""))), "Missing evidence revision")
    contracts, patterns, transitions = (model[k] for k in ("contracts", "patterns", "transitions"))
    parsed = {}

    def evidence(ref):
        path = PurePosixPath(ref["path"])
        require(not path.is_absolute() and ".." not in path.parts, "Invalid evidence path")
        file = root.joinpath(*path.parts)
        require(file.is_file(), f"Missing evidence file: {path}")
        line = ref["line"]
        require(type(line) is int and line >= 1, "Invalid evidence line")
        symbol = ref["symbol"]
        if path not in parsed:
            source = file.read_text(encoding="utf-8")
            nodes = list(ast.walk(ast.parse(source))) if file.suffix == ".py" else []
            parsed[path] = (len(source.splitlines()), nodes)
        lines, nodes = parsed[path]
        require(line <= lines, f"Evidence outside file: {path}:{line}")
        if symbol is not None:
            require(nonempty(symbol) and any(
                isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                and node.name == symbol and node.lineno == line for node in nodes
            ), f"Evidence symbol/line changed: {path}:{line} {symbol}")

    for cid, contract in contracts.items():
        for key in ("title", "form", "version", "validation_before", "validation_after", "failure", "retry", "limitations"):
            require(nonempty(contract.get(key)), f"Missing {cid}.{key}")
        require(contract["status"] in STATUSES, f"Unknown contract status: {cid}")
        for key in ("inputs", "outputs"):
            require(isinstance(contract[key], list) and contract[key] and all(map(nonempty, contract[key])), f"Missing {cid}.{key}")
        require(bool(contract["evidence"]), f"Contract without evidence: {cid}")
        for ref in contract["evidence"]:
            evidence(ref)
        for example in contract["examples"]:
            require(all(nonempty(example.get(k)) for k in ("label", "expected", "scope")), f"Incomplete example: {cid}")
            require(isinstance(example.get("input"), (list, dict)), f"Invalid example payload: {cid}")
            evidence(example["evidence"])

    for pid, pattern in patterns.items():
        require(pattern["execution"] in KINDS | {"human"}, f"Invalid execution: {pid}")
        require(pattern["selection"] in KINDS, f"Invalid selection: {pid}")
        require(bool(pattern["contract_refs"]) and set(pattern["contract_refs"]) <= contracts.keys(), f"Unknown contract reference: {pid}")
        for key in ("actor", "selector", "success_condition", "alternative", "limitation"):
            require(nonempty(pattern.get(key)), f"Missing {pid}.{key}")

    require(set(transitions) == {s["id"] for s in scenarios["scenarios"]}, "Scenario coverage mismatch")
    for scenario in scenarios["scenarios"]:
        bindings = transitions[scenario["id"]]
        require(set(bindings) == {s["id"] for s in scenario["steps"]}, f"Step coverage mismatch: {scenario['id']}")
        for step in scenario["steps"]:
            binding = bindings[step["id"]]
            require(binding["pattern"] in patterns, "Unknown transition pattern")
            require(binding["next"] == step["next"], "Success route mismatch")
            require(binding["failure_target"] == step["on_failure"]["resume_at"], "Failure route mismatch")


def main():
    read = lambda name: json.loads((SOURCE / name).read_text(encoding="utf-8"))
    validate(read("explorer-contracts.json"), read("explorer-scenarios.json"))
    print("Explorer contracts and evidence validated")


if __name__ == "__main__":
    main()
