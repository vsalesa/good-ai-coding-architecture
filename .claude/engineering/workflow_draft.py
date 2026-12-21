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


def generate(mode, evaluations, by_reference=False):
    template = Path(__file__).with_name("templates") / "preimplementation-plan.json"
    plan = json.loads(template.read_text(encoding="utf-8"))
    plan.update(title="", goal="", architecture="", scaffold="", mode=mode, constraints=[], unknowns=[])
    # No blank candidate row to delete: add a candidate with a `candidate|...` line only when there is one.
    plan["skill_discovery"].update(status="", summary="", queries=[], candidates=[])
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
    chosen = [r for r in selected if r["group"] in {"design", "data_contracts", "quality"}
              or r["group"].endswith("/patterns")]
    if by_reference:  # the evaluation is the one place these rows live; the plan names them and expand() reads them back
        plan["options"] = [{"row": r["id"]} for r in options]
        plan["patterns"] = [{"row": r["id"]} for r in chosen]
    else:
        plan["options"] = [_option(r) for r in options]
        plan["patterns"] = [_pattern(r) for r in chosen]
    tools = {}
    for row in selected:
        if row["group"].endswith("/tools"):
            tools.setdefault(row["candidate"], row)
    plan["tools"] = [({"id": f"T{number}", "row": r["id"], "version": "", "operation": ""} if by_reference
                      else {"id": f"T{number}", **_tool(r)})
                     for number, (name, r) in enumerate(tools.items(), 1)]
    # No tool row chosen: nothing to write here; GAICA records that every tool candidate was ruled out (plan_derive).
    plan["contracts"] = [{"id": "B1", "expected": "", "baseline": "", "test": ""}]
    plan["changes"] = [new_change("C1")]
    plan["targets"] = [{"metric": "", "target": "", "verification": ""}]
    if any(r["group"] in {"frontend/design_systems", "discovered/design_systems"} for r in evaluations):
        plan["design_contract"] = {"candidate_id": "", **dict.fromkeys(FIELDS, ""), "exceptions": [],
                                   "verification_checks": {key: [] for key in CHECK_CATEGORIES}}
    return plan


def _option(r):
    return {"name": r["candidate"], "evidence": r["source"],
            "tradeoff": r["argument"].get("tradeoff") or r["reason"], "decision": r["decision"]}


def _pattern(r):
    return {"name": r["candidate"], "source": r["source"], "reason": r["reason"], "decision": r["decision"]}


def _tool(r):
    return {"name": r["candidate"], "version": "", "source": r["source"], "operation": "",
            "decision": r["decision"], "reason": r["reason"]}


def expand(plan, evaluations):
    """The full plan a reference plan stands for: `{"row": id}` entries read their values from the evaluation row.

    Values written explicitly beside `row` win (a tool's version, an operation); nothing else is copied into the plan
    file, so the evaluation stays the single place the rows live. The sealed bundle stores the expanded plan.
    """
    import copy
    rows = {r["id"]: r for r in evaluations}
    full = copy.deepcopy(plan)
    for key, build in (("options", _option), ("patterns", _pattern), ("tools", _tool)):
        entries = []
        for entry in full.get(key, []):
            if isinstance(entry, dict) and "row" in entry:
                if entry["row"] not in rows:
                    raise ValueError(f"Plan {key} refers to evaluation row {entry['row']}, which does not exist")
                merged = build(rows[entry["row"]])
                merged.update({k: v for k, v in entry.items() if k != "row" and v not in ("", None)})
                entry = merged
            entries.append(entry)
        if key in full:
            full[key] = entries
    return full
