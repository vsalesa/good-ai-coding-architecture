"""One line per row: the model sends the judgment, the controller writes the full row.

Line format (split on the first four ``|`` only, so the reason may contain ``|``):
    <id or exact candidate name>|REJECT or NOT_APPLICABLE|BASIS|source|reason
For APPLY, EVALUATE and DEFER the line carries the whole argument:
    <id>|APPLY|BASIS|source|reason|premise|analysis|tradeoff|conclusion|next_action
(next_action may be empty only for DEFER). Identity and the standard automation block are controller-owned.
Two more kinds of row stay on a line instead of a hand-written JSON draft:
  * a selected tool or scaffold (APPLY/EVALUATE) adds three automation fields at the end of the long line:
        ...|next_action|AUTOMATION_STATUS|existing_tool|automation_reason
    AUTOMATION_STATUS is EXISTING or PARTIAL (name the existing tool; the controller sets REUSE) or NONE
    (existing_tool empty; the controller defers the extraction). Proposing a new reusable artifact (PERSIST) stays in the draft.
  * a rework row cites project files in a last field, items separated by " ;; ":
        path:FIRST-LAST=what the lines show   or   path=what the whole file shows (only for empty, binary or oversize files)
    Rework rows other than NOT_APPLICABLE with a basis that is not the project need this field.
"""
from workflow_evidence import BASIS, SHORT_ARGUMENT, text
from workflow_facets import AUTOMATION

LINE_FIELDS = 5
LONG_FIELDS = 10
AUTOMATION_FIELDS = 3
LONG_DECISIONS = {"APPLY", "EVALUATE", "DEFER"}
AUTOMATION_STATUSES = {"EXISTING", "PARTIAL", "NONE"}
SEPARATOR = " ;; "


def _anchors(field, initial):
    """Parse ``path:12-30=observation`` items; raise ValueError naming the first bad item."""
    anchors = []
    for item in field.split(SEPARATOR):
        item = item.strip()
        where, _, observation = item.partition("=")
        if not where.strip() or not observation.strip():
            raise ValueError(f"evidence item {item[:40]!r} must look like path:FIRST-LAST=what it shows (or path=what it shows)")
        where = where.strip()
        path, _, span = where.rpartition(":")
        anchor = {"observation": text(observation, "evidence observation")}
        if path and span.replace("-", "").isdigit() and span.count("-") <= 1:
            first, _, last = span.partition("-")
            anchor.update(path=path, kind="lines", start_line=int(first), end_line=int(last or first))
        else:
            anchor.update(path=where, kind="file")
        if isinstance(initial, dict) and anchor["path"] not in initial:
            raise ValueError(f"evidence path {anchor['path']!r} is not a file inventoried when the project was initialised")
        anchors.append(anchor)
    return anchors


def _needs_automation(row, decision):
    return decision in {"APPLY", "EVALUATE"} and row["group"].endswith(("/tools", "/scaffolds"))


def _needs_evidence(mode, decision, basis):
    return mode == "rework" and not (decision == "NOT_APPLICABLE" and basis != "OBSERVED_PROJECT")


def apply(rows, source, mode, initial=None):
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
        head = [p.strip() for p in line.split("|", 3)]
        ref, decision, basis = (head + ["", "", ""])[:3]
        row = by_id.get(ref)
        if row is None:
            matches = by_name.get(ref, [])
            row = matches[0] if len(matches) == 1 else None
            if row is None:
                errors.append(f"line {number}: {'ambiguous' if matches else 'unknown'} candidate {ref!r}; expected a row id or exact candidate name (see: workflow.py query next)")
                continue
        long_line = decision in LONG_DECISIONS
        automated = long_line and _needs_automation(row, decision)
        evidenced = _needs_evidence(mode, decision, basis) if decision in SHORT_ARGUMENT | LONG_DECISIONS else False
        width = (LONG_FIELDS if long_line else LINE_FIELDS) + (AUTOMATION_FIELDS if automated else 0) + (1 if evidenced else 0)
        parts = [p.strip() for p in line.split("|", width - 1)]
        if len(parts) != width:
            shape = ("ref|DECISION|BASIS|source|reason|premise|analysis|tradeoff|conclusion|next_action" if long_line
                     else "ref|DECISION|BASIS|source|reason")
            shape += "|AUTOMATION_STATUS|existing_tool|automation_reason" if automated else ""
            shape += "|path:FIRST-LAST=what it shows ;; path2=what it shows" if evidenced else ""
            errors.append(f"line {number}: expected {width} fields {shape}"
                          + ("" if long_line or decision in SHORT_ARGUMENT else
                             " (DECISION REJECT or NOT_APPLICABLE; APPLY/EVALUATE/DEFER take the long form)")
                          + f"; got {len(parts)}")
            continue
        ref, decision, basis, origin, reason = parts[:5]
        extra = parts[5:]
        evidence_field = extra.pop() if evidenced else None
        automation_fields = extra[-AUTOMATION_FIELDS:] if automated else []
        if automated:
            extra = extra[:-AUTOMATION_FIELDS]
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
        if long_line and mode != "greenfield" and not evidenced:
            errors.append(f"line {number}: a rework row other than NOT_APPLICABLE needs file evidence on the line")
            continue
        if basis not in allowed:
            errors.append(f"line {number}: expected BASIS one of {', '.join(sorted(allowed))}; got {basis or 'nothing'}")
            continue
        try:
            origin, reason = text(origin, "source"), text(reason, "reason")
            anchors = _anchors(evidence_field, initial) if evidenced else []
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
        automation = dict(AUTOMATION)
        if automated:
            status, existing, why = automation_fields
            if status not in AUTOMATION_STATUSES:
                errors.append(f"line {number}: AUTOMATION_STATUS must be EXISTING, PARTIAL or NONE (is there a deterministic tool that already does this work?); got {status or 'nothing'}")
                continue
            try:
                why = text(why, "automation reason")
                existing = text(existing, "existing_tool") if status != "NONE" else ""
            except ValueError as exc:
                errors.append(f"line {number}: {exc}" + (" (NONE takes an empty existing_tool)" if status == "NONE" else ""))
                continue
            if status == "NONE" and automation_fields[1]:
                errors.append(f"line {number}: AUTOMATION_STATUS NONE takes an empty existing_tool")
                continue
            automation = {"status": status, "existing_tool": existing, "proposal": {}, "reason": why,
                          "decision": "REUSE" if status != "NONE" else "DEFER"}
        planned.append((row, decision, argument, origin, reason, next_action, anchors, automation))
    if errors:
        raise ValueError("Fill rejected, nothing written:\n" + "\n".join(errors))
    for row, decision, argument, origin, reason, next_action, anchors, automation in planned:
        row.update(decision=decision, source=origin, reason=reason, next_action=next_action,
                   argument=argument, evidence=anchors, automation=automation)
    return len(planned)
