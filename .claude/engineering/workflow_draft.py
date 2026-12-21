"""Generate a planning draft from reviewed candidate data, without inventing decisions."""
from __future__ import annotations

import json
from design_contract import FIELDS, CHECK_CATEGORIES
from pathlib import Path


def new_change(identity):
    """Use one shape for the draft placeholder and every step added during planning."""
    return {"id": identity, "title": "", "paths": [], "risk": "", "depends_on": [],
            "method": "", "tools": [], "reason": "", "contracts": [], "impacts": ["unknown"],
            "verification": "", "rollback": "", "check_ids": [], "operation_ids": []}


def generate(mode, evaluations):
    template = Path(__file__).with_name("templates") / "preimplementation-plan.json"
    plan = json.loads(template.read_text(encoding="utf-8"))
    plan.update(title="", goal="", architecture="", scaffold="", mode=mode, constraints=[], unknowns=[])
    plan["skill_discovery"].update(status="", summary="", queries=[], candidates=[
        dict.fromkeys(("name", "source", "revision", "decision", "reason", "evidence", "installation"), "")])
    plan["superpowers"] = [{"skill": "brainstorming", "status": "", "evidence": ""}]
    for key in ("current", "target"):
        plan[key] = {"nodes": [{"id": "app", "label": "", "evidence": ""}], "edges": []}
    if mode == "greenfield":
        plan["current"]["nodes"][0].update(label="No inventoried implementation",
            evidence="Greenfield evidence mode; initial inventory contained no implementation artifacts.")
    # Exact copies of reviewed dispositions are useful material, not new choices.
    selected = [r for r in evaluations if r["decision"] in {"APPLY", "EVALUATE"}]
    options = [r for r in evaluations if r["group"] == "architecture"
               or (r["group"].endswith("/scaffolds") and r["decision"] in {"APPLY", "EVALUATE"})]
    plan["options"] = [{"name": r["candidate"], "evidence": r["source"],
                        "tradeoff": r["argument"].get("tradeoff") or r["reason"], "decision": r["decision"]}
                       for r in options]
    plan["patterns"] = [{"name": r["candidate"], "source": r["source"],
                         "reason": r["reason"], "decision": r["decision"]}
                        for r in selected if r["group"] in {"design", "data_contracts", "quality"}
                        or r["group"].endswith("/patterns")]
    tools = {}
    for row in selected:
        if row["group"].endswith("/tools"):
            tools.setdefault(row["candidate"], row)
    plan["tools"] = [{"id": f"T{number}", "name": name, "version": "", "source": r["source"],
                      "operation": "", "decision": r["decision"], "reason": r["reason"]}
                     for number, (name, r) in enumerate(tools.items(), 1)]
    if not plan["tools"]:
        plan["tools"] = [{"id": "T1", "name": "", "version": "", "source": "", "operation": "",
                          "decision": "", "reason": ""}]
    plan["contracts"] = [{"id": "B1", "expected": "", "baseline": "", "test": ""}]
    plan["changes"] = [new_change("C1")]
    plan["targets"] = [{"metric": "", "target": "", "verification": ""}]
    if any(r["group"] in {"frontend/design_systems", "discovered/design_systems"} for r in evaluations):
        plan["design_contract"] = {"candidate_id": "", **dict.fromkeys(FIELDS, ""), "exceptions": [],
                                   "verification_checks": {key: [] for key in CHECK_CATEGORIES}}
    return plan
