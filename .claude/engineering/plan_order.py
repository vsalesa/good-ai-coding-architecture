"""Deterministic step order and a plain-language plan card, both computed by the controller (never by the model)."""


def order_steps(plan):
    """Order plan['changes'] by depends_on (stable topological sort); returns the ids that moved. Raises on unknown ids or cycles."""
    steps = plan["changes"]
    ids = [s["id"] for s in steps]
    if len(set(ids)) != len(ids):
        raise ValueError("Step ids must be unique; found a repeated id")
    for step in steps:
        unknown = sorted(set(step.get("depends_on", [])) - set(ids))
        if unknown:
            raise ValueError(f"Step {step['id']} depends on {', '.join(unknown)}, which is not a step of this plan "
                             f"(steps: {', '.join(ids)})")
        if step["id"] in step.get("depends_on", []):
            raise ValueError(f"Step {step['id']} depends on itself")
    ordered, placed = [], set()
    pending = list(steps)
    while pending:
        ready = next((s for s in pending if set(s.get("depends_on", [])) <= placed), None)
        if ready is None:
            raise ValueError("Steps depend on each other in a circle: " + ", ".join(s["id"] for s in pending)
                             + "; remove one dependency")
        ordered.append(ready)
        placed.add(ready["id"])
        pending.remove(ready)
    plan["changes"] = ordered
    return [s["id"] for s, old in zip(ordered, steps) if s is not old]


def card(plan, filled=()):
    """Plain text the person can read: steps in the computed order, what each touches, what it depends on, its tests."""
    cases = (plan.get("testing") or {}).get("cases", [])
    lines = [f"Plan: {plan.get('title') or plan.get('goal') or 'the requested change'}", ""]
    for number, step in enumerate(plan["changes"], 1):
        lines.append(f"{number}. {step['id']} - {step['title']}  (risk: {step['risk']})")
        lines.append("   Touches: " + (", ".join(step["paths"]) or "nothing in the project"))
        lines.append("   Needs first: " + (", ".join(step["depends_on"]) or "nothing"))
        mine = [c for c in cases if c["contract_id"] in step["contracts"]]
        tests = [c["test_ref"] for c in mine] or ["no planned test case"]
        lines.append("   Tests: " + "; ".join(tests) + (f"  (run by: {', '.join(step['check_ids'])})" if step["check_ids"] else ""))
    if filled:
        lines += ["", "Filled in by GAICA (not by the assistant; check them):",
                  *[f"- {f['where']}: {f['value']}  ({f['why']})" for f in filled]]
    return "\n".join(lines)
