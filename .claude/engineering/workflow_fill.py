"""One line per simple row: the model sends the judgment, the controller writes the full row.

Line format (split on the first four ``|`` only, so the reason may contain ``|``):
    <id or exact candidate name>|REJECT or NOT_APPLICABLE|BASIS|source|reason
Identity and the standard automation block are controller-owned. Decisions that need a full argument,
next action or a real automation assessment (APPLY, EVALUATE, DEFER) stay in the JSON draft.
"""
from workflow_evidence import BASIS, SHORT_ARGUMENT, text
from workflow_facets import AUTOMATION

LINE_FIELDS = 5


def apply(rows, source, mode):
    """Return (rows updated in place, count); raise ValueError listing every bad line, changing nothing."""
    by_id = {r["id"]: r for r in rows}
    by_name = {}
    for row in rows:
        by_name.setdefault(row["candidate"], []).append(row)
    allowed = BASIS - ({"OBSERVED_PROJECT"} if mode == "greenfield" else set())
    errors, planned, seen = [], [], set()
    for number, raw in enumerate(source.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|", LINE_FIELDS - 1)]
        if len(parts) != LINE_FIELDS:
            errors.append(f"line {number}: expected 5 fields ref|DECISION|BASIS|source|reason with DECISION REJECT or NOT_APPLICABLE; got {len(parts)}")
            continue
        ref, decision, basis, origin, reason = parts
        row = by_id.get(ref)
        if row is None:
            matches = by_name.get(ref, [])
            row = matches[0] if len(matches) == 1 else None
            if row is None:
                errors.append(f"line {number}: {'ambiguous' if matches else 'unknown'} candidate {ref!r}; expected a row id or exact candidate name (see: workflow.py query next)")
                continue
        if row["id"] in seen:
            errors.append(f"line {number}: {row['candidate']} appears twice")
            continue
        seen.add(row["id"])
        if row.get("decision"):
            errors.append(f"line {number}: {row['candidate']} is already decided; edit it with repair")
            continue
        if decision not in SHORT_ARGUMENT:
            errors.append(f"line {number}: expected DECISION REJECT or NOT_APPLICABLE; got {decision or 'nothing'} (APPLY, EVALUATE and DEFER go in the JSON draft)")
            continue
        if basis not in allowed:
            errors.append(f"line {number}: expected BASIS one of {', '.join(sorted(allowed))}; got {basis or 'nothing'}")
            continue
        if mode == "rework" and (decision != "NOT_APPLICABLE" or basis == "OBSERVED_PROJECT"):
            errors.append(f"line {number}: in rework only NOT_APPLICABLE with a non-project basis fits a line; "
                          "other rows need file evidence in the JSON draft")
            continue
        try:
            origin, reason = text(origin, "source"), text(reason, "reason")
        except ValueError as exc:
            errors.append(f"line {number}: {exc}")
            continue
        planned.append((row, decision, basis, origin, reason))
    if errors:
        raise ValueError("Fill rejected, nothing written:\n" + "\n".join(errors))
    for row, decision, basis, origin, reason in planned:
        row.update(decision=decision, source=origin, reason=reason, next_action="",
                   argument={"basis": basis}, evidence=[], automation=dict(AUTOMATION))
    return len(planned)
