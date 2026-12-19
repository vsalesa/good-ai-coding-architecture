"""One line per simple row: the model sends the judgment, the controller writes the full row.

Line format (split on the first four ``|`` only, so the reason may contain ``|``):
    <id or exact candidate name>|REJECT or NOT_APPLICABLE|BASIS|source|reason
For APPLY, EVALUATE and DEFER (greenfield, not tool/scaffold rows) the line carries the whole argument:
    <id>|APPLY|BASIS|source|reason|premise|analysis|tradeoff|conclusion|next_action
(next_action may be empty only for DEFER). Identity and the standard automation block are controller-owned.
Rework rows (file anchors) and tool/scaffold rows (automation assessment) stay in the JSON draft.
"""
from workflow_evidence import BASIS, SHORT_ARGUMENT, text
from workflow_facets import AUTOMATION

LINE_FIELDS = 5
LONG_FIELDS = 10
LONG_DECISIONS = {"APPLY", "EVALUATE", "DEFER"}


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
        head = line.split("|", 2)
        long_line = len(head) > 1 and head[1].strip() in LONG_DECISIONS
        width = LONG_FIELDS if long_line else LINE_FIELDS
        parts = [p.strip() for p in line.split("|", width - 1)]
        if len(parts) != width:
            errors.append(f"line {number}: expected {width} fields "
                          + ("ref|DECISION|BASIS|source|reason|premise|analysis|tradeoff|conclusion|next_action" if long_line
                             else "ref|DECISION|BASIS|source|reason with DECISION REJECT or NOT_APPLICABLE (or APPLY/EVALUATE/DEFER with 10 fields)")
                          + f"; got {len(parts)}")
            continue
        ref, decision, basis, origin, reason = parts[:5]
        extra = parts[5:]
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
        if decision not in SHORT_ARGUMENT | LONG_DECISIONS:
            errors.append(f"line {number}: expected DECISION one of APPLY, EVALUATE, DEFER, REJECT, NOT_APPLICABLE; got {decision or 'nothing'}")
            continue
        if long_line and (mode != "greenfield" or row["group"].endswith(("/tools", "/scaffolds"))):
            errors.append(f"line {number}: APPLY/EVALUATE/DEFER lines fit greenfield rows that are not tools or scaffolds; "
                          "write this row in the JSON draft")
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
        argument = {"basis": basis}
        next_action = ""
        if long_line:
            try:
                fields = {k: text(v, k) for k, v in zip(("premise", "analysis", "tradeoff", "conclusion"), extra[:4])}
                next_action = extra[4] if decision == "DEFER" else text(extra[4], "next_action")
            except ValueError as exc:
                errors.append(f"line {number}: {exc}")
                continue
            if len({" ".join(v.casefold().split()) for v in fields.values()}) != 4:
                errors.append(f"line {number}: premise, analysis, tradeoff and conclusion must be four different texts")
                continue
            argument.update(fields)
        planned.append((row, decision, argument, origin, reason, next_action))
    if errors:
        raise ValueError("Fill rejected, nothing written:\n" + "\n".join(errors))
    for row, decision, argument, origin, reason, next_action in planned:
        row.update(decision=decision, source=origin, reason=reason, next_action=next_action,
                   argument=argument, evidence=[], automation=dict(AUTOMATION))
    return len(planned)
