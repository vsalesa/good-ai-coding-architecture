"""One line per plan record: the model sends the content, the controller keeps the plan's shape.

Used by ``fill --lines -`` during PLANNING. Lines are ``kind|field|field...``; a list field uses ``;`` between items.
    plan|title|goal|architecture|scaffold
    skill|status|summary|query;query
    brainstorm|status|evidence
    node|current or target|id|label|evidence
    contract|id|expected|baseline|test
    change|id|title|paths|method|reason|contracts|tools|check_ids|operation_ids
    case|id|contract_id|kind|scenario|expected|test_ref|check_id
    framework|name|reason|evidence|check_ids
    target|metric|target|verification
    tool|id|name|version|source|operation|decision|reason
    candidate|name|source|revision|decision|reason|evidence|installation   (a skill candidate, if there is one)
    design|candidate_id|revision|rationale|token_source|typography|spacing|color_roles|components|responsive_strategy|interaction_patterns|accessibility_target|verification_strategy|exceptions
    designcheck|category|check_ids          (visual category -> approved checks; GAICA fills it when one check exists)
    na|contract_id|technique|reason          (a core technique with no case, justified)
Records with an id are updated in place or added; the placeholder rows are replaced. Controller-owned parts (mode,
options, patterns, tools, risk/rollback/verification derived by GAICA, N/A rows) cannot be written here.
"""

SPEC = {
    "plan": ("title", "goal", "architecture", "scaffold"),
    "skill": ("status", "summary", "queries"),
    "brainstorm": ("status", "evidence"),
    "node": ("side", "id", "label", "evidence"),
    "contract": ("id", "expected", "baseline", "test"),
    "change": ("id", "title", "paths", "method", "reason", "contracts", "tools", "check_ids", "operation_ids"),
    "case": ("id", "contract_id", "kind", "scenario", "expected", "test_ref", "check_id"),
    "framework": ("name", "reason", "evidence", "check_ids"),
    "target": ("metric", "target", "verification"),
    "tool": ("id", "name", "version", "source", "operation", "decision", "reason"),
    "na": ("contract_id", "technique", "reason"),
    "candidate": ("name", "source", "revision", "decision", "reason", "evidence", "installation"),
    "design": ("candidate_id", "revision", "rationale", "token_source", "typography", "spacing", "color_roles", "components",
               "responsive_strategy", "interaction_patterns", "accessibility_target", "verification_strategy", "exceptions"),
    "designcheck": ("category", "check_ids"),
}
LISTS = {"queries", "paths", "contracts", "tools", "check_ids", "operation_ids", "exceptions"}


def _items(text):
    return [part.strip() for part in text.split(";") if part.strip()]


# Fields GAICA derives into an untouched placeholder at review; they must not make it look filled in.
DERIVED = ("impacts", "id", "check_id", "check_ids", "verification", "rollback", "risk")


def _blank(item):
    return all(v in ("", [], None, ["unknown"]) or (isinstance(v, dict) and not any(v.values()))
               for k, v in item.items() if k not in DERIVED) if isinstance(item, dict) else False


def _upsert(items, key, record):
    """Update the record with the same key; else replace a blank placeholder; else append."""
    for item in items:
        if key and item.get(key[0]) == record.get(key[0]):
            item.update(record)
            return
    for index, item in enumerate(items):
        if _blank(item):
            items[index] = {**item, **record}
            return
    items.append(record)


def parse(source):
    errors, records = [], []
    for number, raw in enumerate(source.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        kind, _, rest = line.partition("|")
        fields = SPEC.get(kind.strip().lower())
        if fields is None:
            errors.append(f"line {number}: unknown record '{kind}'; use one of {', '.join(SPEC)}")
            continue
        parts = rest.split("|", len(fields) - 1)
        if len(parts) != len(fields):
            errors.append(f"line {number}: {kind} expects {len(fields)} parts ({'|'.join(fields)}); got {len(parts)}")
            continue
        values = {}
        for name, value in zip(fields, parts):
            value = value.strip()
            values[name] = _items(value) if name in LISTS else value
        for name in ("id", "name", "metric") if kind.strip().lower() != "plan" else ():
            if name in values and not values[name]:
                errors.append(f"line {number}: {kind} needs a non-empty {name}")
        if kind.strip().lower() == "designcheck":
            from design_contract import CHECK_CATEGORIES
            if values["category"] not in CHECK_CATEGORIES:
                errors.append(f"line {number}: designcheck category must be one of {', '.join(CHECK_CATEGORIES)}; got '{values['category']}'")
        if kind.strip().lower() == "na":
            from plan_report import TEST_KINDS
            if values["technique"] not in TEST_KINDS:
                errors.append(f"line {number}: na technique must be one of {', '.join(sorted(TEST_KINDS))}; got '{values['technique']}'")
            if not values["contract_id"] or not values["reason"]:
                errors.append(f"line {number}: na needs a contract id and a reason")
        if kind.strip().lower() == "node" and values["side"] not in ("current", "target"):
            errors.append(f"line {number}: node side must be 'current' or 'target'; got '{values['side']}'")
        records.append((kind.strip().lower(), values))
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
            _upsert(plan["changes"], ("id",), v)
        elif kind == "target":
            _upsert(plan["targets"], ("metric",), v)
        elif kind == "case":
            testing = plan.setdefault("testing", {"frameworks": [], "cases": [], "not_applicable": {}})
            _upsert(testing["cases"], ("id",), v)
        elif kind == "framework":
            testing = plan.setdefault("testing", {"frameworks": [], "cases": [], "not_applicable": {}})
            _upsert(testing["frameworks"], ("name",), v)
        elif kind == "candidate":
            _upsert(plan["skill_discovery"]["candidates"], ("name",), v)
        elif kind == "design":
            from design_contract import CHECK_CATEGORIES
            design = plan.setdefault("design_contract", {"verification_checks": {k: [] for k in CHECK_CATEGORIES}})
            design.update(v)
            design.setdefault("verification_checks", {k: [] for k in CHECK_CATEGORIES})
        elif kind == "designcheck":
            design = plan.setdefault("design_contract", {})
            design.setdefault("verification_checks", {})[v["category"]] = v["check_ids"]
        elif kind == "tool":
            _upsert(plan["tools"], ("id",), v)
        elif kind == "na":
            testing = plan.setdefault("testing", {"frameworks": [], "cases": [], "not_applicable": {}})
            testing.setdefault("not_applicable", {}).setdefault(v["contract_id"], {})[v["technique"]] = v["reason"]
    testing = plan.get("testing")
    if testing and any(kind == "na" for kind, _ in records):
        known = {c.get("id") for c in plan.get("contracts", [])}
        # The draft's guessed placeholder (e.g. an empty B1) is dropped once the contracts have their real ids.
        testing["not_applicable"] = {k: v for k, v in testing["not_applicable"].items() if v or k in known}
    return len(records)
