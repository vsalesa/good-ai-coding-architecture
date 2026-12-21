"""One line per plan record: the model sends the content, the controller keeps the plan's shape.

Used by ``fill --lines -`` during PLANNING. Lines are ``kind|field|field...``; a list field uses ``;`` between items.
    plan|title|goal|architecture|scaffold
    skill|status|summary|query;query
    brainstorm|status|evidence
    node|current or target|id|label|evidence
    contract|id|expected|baseline|test
    change|id|title|paths|method|reason|contracts|tools|check_ids|operation_ids|depends_on
    case|id|contract_id|kind|scenario|expected|test_ref|check_id
    framework|name|reason|evidence|check_ids
    target|metric|target|verification
The final depends_on list is optional. Omission preserves dependencies on edit and
means independent on insert. An explicit empty final column clears dependencies.
Records with an id are updated in place or added; the placeholder rows are replaced. Controller-owned parts (mode,
options, patterns, tools, risk/rollback/verification derived by GAICA, N/A rows) cannot be written here.
"""

from workflow_draft import new_change

SPEC = {
    "plan": ("title", "goal", "architecture", "scaffold"),
    "skill": ("status", "summary", "queries"),
    "brainstorm": ("status", "evidence"),
    "node": ("side", "id", "label", "evidence"),
    "contract": ("id", "expected", "baseline", "test"),
    "change": ("id", "title", "paths", "method", "reason", "contracts", "tools", "check_ids", "operation_ids", "depends_on"),
    "case": ("id", "contract_id", "kind", "scenario", "expected", "test_ref", "check_id"),
    "framework": ("name", "reason", "evidence", "check_ids"),
    "target": ("metric", "target", "verification"),
}
LISTS = {"depends_on", "queries", "paths", "contracts", "tools", "check_ids", "operation_ids"}


def _items(text):
    return [part.strip() for part in text.split(";") if part.strip()]


def _blank(item):
    return all(v in ("", [], None, ["unknown"]) or (isinstance(v, dict) and not any(v.values()))
               for k, v in item.items() if k not in ("impacts", "id")) if isinstance(item, dict) else False


def _upsert(items, key, record):
    """Update the record with the same key; else replace a blank placeholder; else append."""
    for item in items:
        if key and item.get(key[0]) == record.get(key[0]):
            item.update(record)
            return item
    for index, item in enumerate(items):
        if _blank(item):
            items[index] = {**item, **record}
            return items[index]
    items.append(record)
    return record


def parse(source):
    errors, records = [], []
    for number, raw in enumerate(source.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        kind, _, rest = line.partition("|")
        kind = kind.strip().lower()
        fields = SPEC.get(kind)
        if fields is None:
            errors.append(f"line {number}: unknown record '{kind}'; use one of {', '.join(SPEC)}")
            continue
        parts = rest.split("|") if kind == "change" else rest.split("|", len(fields) - 1)
        required = fields[:-1] if kind == "change" else fields
        if len(parts) == len(required):
            fields = required  # An omitted trailing column must not clear an existing dependency.
        elif len(parts) != len(fields):
            optional = " plus optional depends_on" if kind == "change" else ""
            errors.append(f"line {number}: {kind} expects {len(required)} parts{optional} "
                          f"({'|'.join(fields)}); got {len(parts)}")
            continue
        values = {}
        for name, value in zip(fields, parts):
            value = value.strip()
            values[name] = _items(value) if name in LISTS else value
        for name in ("id", "name", "metric") if kind != "plan" else ():
            if name in values and not values[name]:
                errors.append(f"line {number}: {kind} needs a non-empty {name}")
        if kind == "node" and values["side"] not in ("current", "target"):
            errors.append(f"line {number}: node side must be 'current' or 'target'; got '{values['side']}'")
        records.append((kind, values))
    return errors, records


def apply(plan, source):
    """Update ``plan`` in place; raise ValueError listing every bad line (and change nothing)."""
    errors, records = parse(source)
    if errors:
        raise ValueError("Plan lines rejected:\n" + "\n".join(errors))
    for kind, v in records:
        if kind == "plan":
            plan.update(v)
        elif kind == "skill":
            plan["skill_discovery"].update(status=v["status"], summary=v["summary"], queries=v["queries"])
        elif kind == "brainstorm":
            plan["superpowers"] = [{"skill": "brainstorming", **v}]
        elif kind == "node":
            side = v.pop("side")
            _upsert(plan[side]["nodes"], ("id",), v)
        elif kind == "contract":
            _upsert(plan["contracts"], ("id",), v)
        elif kind == "change":
            step = _upsert(plan["changes"], ("id",), v)
            for field, default in new_change(v["id"]).items():
                step.setdefault(field, default)  # Also repair partial, unsealed rows edited by id.
        elif kind == "target":
            _upsert(plan["targets"], ("metric",), v)
        elif kind == "case":
            testing = plan.setdefault("testing", {"frameworks": [], "cases": [], "not_applicable": {}})
            _upsert(testing["cases"], ("id",), v)
        elif kind == "framework":
            testing = plan.setdefault("testing", {"frameworks": [], "cases": [], "not_applicable": {}})
            _upsert(testing["frameworks"], ("name",), v)
    return len(records)
