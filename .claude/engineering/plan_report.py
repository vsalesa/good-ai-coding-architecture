"""Render a structured change proposal and measured BEFORE inventory as Markdown."""
from __future__ import annotations

import argparse
from collections import Counter
import html
import json
from pathlib import Path
import re
import sys

from scorecard import validate as validate_scorecard

MARKER = "<!-- GAICA-PREIMPLEMENTATION-REPORT v1 -->"
ID = re.compile(r"[A-Za-z][A-Za-z0-9_]*\Z")
DISCOVERY_STATUSES = {"SEARCHED", "PARTIAL", "UNAVAILABLE"}
SKILL_DECISIONS = {"use installed", "recommend install", "reject", "defer"}
RISKS = {"low", "medium", "high"}
METHODS = {"generator", "codemod", "migration", "formatter", "contract generation", "tool check", "manual", "provision"}


def require_text(obj, fields):
    for key in fields:
        if not isinstance(obj.get(key), str) or not obj[key].strip():
            raise ValueError(f"Missing/non-text field: {key}")


def index(rows):
    if not isinstance(rows, list):
        raise ValueError("Expected a list of records")
    result = {}
    for row in rows:
        require_text(row, ["id"])
        key = row["id"]
        if not ID.fullmatch(key) or key in result:
            raise ValueError(f"Invalid or duplicate ID: {key}")
        result[key] = row
    return result


def text_list(values, field):
    if not isinstance(values, list) or any(not isinstance(x, str) or not x.strip() for x in values):
        raise ValueError(f"Invalid list: {field}")


def graph(data):
    nodes = index(data["nodes"])
    if not nodes:
        raise ValueError("Architecture graph needs at least one node")
    for node in nodes.values():
        require_text(node, ["label", "evidence"])
    for edge in data["edges"]:
        require_text(edge, ["from", "to", "label"])
        if edge["from"] not in nodes or edge["to"] not in nodes:
            raise ValueError("Architecture edge refers to unknown node")
    return nodes


def validate(plan):
    require_text(plan, ["title", "mode", "goal", "architecture", "scaffold"])
    if plan["mode"] not in {"greenfield", "rework"}:
        raise ValueError("Invalid mode")
    for key in ("constraints", "unknowns"):
        text_list(plan[key], key)
    discovery = plan["skill_discovery"]
    require_text(discovery, ["status", "summary"])
    if discovery["status"] not in DISCOVERY_STATUSES:
        raise ValueError("Record skill discovery outcome")
    text_list(discovery["queries"], "queries")
    if not discovery["queries"]:
        raise ValueError("Record attempted or proposed stack-specific queries")
    for candidate in discovery["candidates"]:
        require_text(candidate, ["name", "source", "revision", "decision", "reason", "evidence", "installation"])
        if candidate["decision"] not in SKILL_DECISIONS:
            raise ValueError("Unknown skill selection outcome")
    if not plan["superpowers"]:
        raise ValueError("Record Superpowers availability/invocation")
    for skill in plan["superpowers"]:
        require_text(skill, ["skill", "status", "evidence"])
    if not plan["options"]:
        raise ValueError("Record architecture alternatives")
    for option in plan["options"]:
        require_text(option, ["name", "evidence", "tradeoff", "decision"])
    for pattern in plan["patterns"]:
        require_text(pattern, ["name", "source", "reason", "decision"])
    if not plan["patterns"]:
        raise ValueError("Record architecture/design pattern selection")
    research = plan.get("agent_research", [])
    if research:
        expected = {t["id"] for t in json.loads(Path(__file__).with_name("agent-research-tracks.json").read_text(encoding="utf-8"))["tracks"]}
        actual = index(research)
        if set(actual) != expected:
            raise ValueError("Agent research must evaluate all configured tracks")
        for track in actual.values():
            require_text(track, ["candidates", "source", "decision", "reason"])
            if track["decision"] not in {"APPLY", "EVALUATE", "REJECT", "DEFER", "NOT_APPLICABLE"}:
                raise ValueError("Unknown agent research track decision")
    graph(plan["current"])
    graph(plan["target"])
    tools = index(plan["tools"])
    for tool in tools.values():
        require_text(tool, ["name", "version", "source", "operation", "decision", "reason"])
    contracts = index(plan["contracts"])
    for contract in contracts.values():
        require_text(contract, ["expected", "baseline", "test"])
    changes = index(plan["changes"])
    if not changes or not contracts or not plan["targets"]:
        raise ValueError("Provide changes, contracts and measurable targets")
    # Dependencies must refer to earlier changes, ensuring an acyclic execution order.
    seen = set()
    for change in changes.values():
        require_text(change, ["title", "risk", "method", "reason", "verification", "rollback"])
        if "depends_on" not in change:
            raise ValueError(f"Step {change['id']} needs depends_on. Refill this change with prerequisite IDs "
                             "or set depends_on to [] in the draft for an independent step.")
        for field in ("paths", "depends_on", "tools", "contracts"):
            text_list(change[field], field)
        if change["risk"] not in RISKS:
            raise ValueError("Invalid risk")
        if (not change["paths"] and change["method"] != "provision") or not change["contracts"]:
            raise ValueError("Each change needs affected paths and behavior contracts")
        if not set(change["depends_on"]) <= seen or not set(change["contracts"]) <= contracts.keys():
            raise ValueError("Unknown or forward dependency/contract")
        if not set(change["tools"]) <= tools.keys():
            raise ValueError("Unknown deterministic tool")
        if change["method"] not in METHODS:
            raise ValueError("Unknown change method")
        if change["method"] != "manual" and not change["tools"]:
            raise ValueError("Tool-driven change requires tool IDs")
        if change["method"] == "manual" and not tools:
            raise ValueError("Record considered tools before choosing manual implementation")
        seen.add(change["id"])
    for target in plan["targets"]:
        require_text(target, ["metric", "target", "verification"])


CORE_TEST_KINDS = {"nominal", "negative", "boundary"}
TEST_KINDS = CORE_TEST_KINDS | {
    "regression", "property", "integration", "contract", "state", "recovery",
    "concurrency", "security", "performance", "accessibility", "compatibility",
    "e2e", "fuzz", "mutation"
}


def validate_testing(plan, approved_checks, required):
    """Check traceability, not the truth or semantic adequacy of the proposed cases."""
    if "testing" not in plan and not required:
        return
    design = plan.get("testing")
    if not isinstance(design, dict):
        raise ValueError("Missing testing design: select frameworks and contract cases before seal")
    frameworks = design.get("frameworks")
    if not isinstance(frameworks, list) or not frameworks:
        raise ValueError("Testing requires at least one selected native or approved framework/check")
    mapped = set()
    for framework in frameworks:
        require_text(framework, ["name", "reason", "evidence"])
        ids = framework.get("check_ids")
        text_list(ids, "testing framework check_ids")
        if not ids or len(ids) != len(set(ids)) or not set(ids) <= approved_checks.keys():
            raise ValueError("Testing framework must map to existing approved executable checks")
        if required and any(not approved_checks[identity].get("require_test_counts")
                            or not approved_checks[identity].get("capture_metrics")
                            for identity in ids):
            raise ValueError("Required testing checks must enable capture_metrics and require_test_counts")
        mapped.update(ids)

    contracts = index(plan["contracts"])
    cases = index(design.get("cases"))
    exclusions = design.get("not_applicable")
    if not cases or not isinstance(exclusions, dict) or not exclusions.keys() <= contracts.keys():
        raise ValueError("Testing needs cases and contract-specific exclusions")
    covered = {key: set() for key in contracts}
    scheduled = {key: {check for step in plan["changes"] if key in step["contracts"]
                       for check in step["check_ids"]} for key in contracts}
    used = set()
    for case in cases.values():
        require_text(case, ["contract_id", "kind", "scenario", "expected", "test_ref", "check_id"])
        contract, kind, check = case["contract_id"], case["kind"], case["check_id"]
        if contract not in contracts or kind not in TEST_KINDS:
            raise ValueError(f"Unknown testing contract or technique in {case['id']}")
        if check not in mapped or check not in scheduled[contract]:
            raise ValueError(f"Testing case {case['id']} needs a selected, approved check scheduled for {contract}")
        covered[contract].add(kind)
        used.add(check)
    if mapped != used:
        raise ValueError("Testing framework checks must be used by at least one concrete test case")
    for contract, kinds in covered.items():
        omitted = exclusions.get(contract, {})
        if not isinstance(omitted, dict) or not omitted.keys() <= TEST_KINDS or omitted.keys() & kinds:
            raise ValueError(f"Invalid or contradictory testing exclusions for {contract}")
        require_text(omitted, omitted.keys())
        if not kinds or not CORE_TEST_KINDS <= kinds | omitted.keys():
            raise ValueError(f"Testing {contract}: cover nominal, negative and boundary or justify each omission")
    validate_check_order(plan)


def test_files(test_ref):
    """Candidate test files named by a case reference; empty when it is free text we cannot resolve."""
    ref = str(test_ref).strip()
    if re.fullmatch(r"[\w./-]+\.py(::\S+)?", ref):
        return [ref.split("::", 1)[0]]
    if re.fullmatch(r"[A-Za-z_]\w*(\.[A-Za-z_]\w*)+", ref):
        parts = ref.split(".")
        return ["/".join(parts[:k]) + ".py" for k in range(1, len(parts))]
    return []


def normalise_check_order(plan):
    """Let the earlier step also create the tests its check needs (deterministic fix instead of a refusal)."""
    from workflow_scope import covers
    steps = plan["changes"]
    moved = []
    for case in (plan.get("testing") or {}).get("cases", []):
        created = found = None
        for candidate in test_files(case["test_ref"]):
            created = next((i for i, step in enumerate(steps) if covers(candidate, step["paths"])), None)
            if created is not None:
                found = candidate
                break
        if created is None:
            continue
        for step in steps[:created]:
            if case["check_id"] in step["check_ids"] and not covers(found, step["paths"]):
                step["paths"] = [*step["paths"], found]
                moved.append({"check": case["check_id"], "step": step["id"], "tests": found, "created_in": steps[created]["id"]})
    return moved


def validate_check_order(plan):
    """A step that runs a check must not precede the step that creates the tests the check runs."""
    from workflow_scope import covers
    steps = plan["changes"]
    for case in (plan.get("testing") or {}).get("cases", []):
        created = found = None
        for candidate in test_files(case["test_ref"]):
            created = next((i for i, step in enumerate(steps) if covers(candidate, step["paths"])), None)
            if created is not None:
                found = candidate
                break
        if created is None:
            continue
        for index, step in enumerate(steps[:created]):
            if case["check_id"] in step["check_ids"]:
                raise ValueError(
                    f"Step {step['id']} runs check '{case['check_id']}' but the tests it needs ({found}) are only created in "
                    f"step {steps[created]['id']}, so {step['id']} could never pass. Create the tests in {step['id']} too "
                    f"(add their path to it) or run the check from {steps[created]['id']} on.")


def testing_section(design):
    return ["## Testing design (planned, not executed)", "",
            "Structural traceability only; the human reviews adequacy and executable checks provide runtime evidence.", "",
            *table(["Framework / native check", "Reason", "Evidence", "Approved checks"],
                   [(f["name"], f["reason"], f["evidence"], ", ".join(f["check_ids"]))
                    for f in design["frameworks"]]),
            *table(["Case", "Contract", "Technique", "Scenario", "Expected", "Test reference", "Check"],
                   [[c[k] for k in ("id", "contract_id", "kind", "scenario", "expected", "test_ref", "check_id")]
                    for c in design["cases"]]),
            *table(["Contract", "Omitted technique", "Reason"],
                   [(contract, kind, reason) for contract, kinds in design["not_applicable"].items()
                    for kind, reason in kinds.items()])]


def cell(value):
    # Prevent table, raw HTML and code-fence injection from evidence values.
    return html.escape(str(value).replace("\n", " ").replace("\r", " "), quote=False).replace("|", "&#124;").replace("`", "&#96;")


def table(headers, rows):
    return ["| " + " | ".join(headers) + " |",
            "| " + " | ".join("---" for _ in headers) + " |",
            *["| " + " | ".join(cell(v) for v in row) + " |" for row in rows], ""]


def mermaid_label(value):
    # Labels are data, never Mermaid syntax.
    return re.sub(r'[^\w .:/()+-]', ' ', str(value), flags=re.UNICODE)[:120]


def diagram(data):
    nodes = graph(data)
    lines = ["```mermaid", "flowchart LR"]
    for key, node in nodes.items():
        lines.append(f'  n_{key}["{mermaid_label(node["label"])}"]')
    for edge in data["edges"]:
        lines.append(f'  n_{edge["from"]} -->|"{mermaid_label(edge["label"])}"| n_{edge["to"]}')
    return [*lines, "```", "", *table(["Component", "Evidence / status"],
                                       [(v["label"], v["evidence"]) for v in nodes.values()])]


def chart(title, counts):
    rows = sorted(counts.items())
    if not rows or sum(counts.values()) == 0:
        return [f"**{title}:** no occurrences in this scope.", ""]
    max_count = max(counts.values())
    return [f"**{title}**", "", "```text",
            *[f"{mermaid_label(k):30} {'█' * max(1, round(24 * n / max_count)) if n else '·'} {n}"
              for k, n in rows], "```", "", *table(["Category", "Count"], rows)]


def render(plan, before):
    validate(plan)
    validate_scorecard(before)
    metrics = before["metrics"]
    out = [MARKER, f"# {cell(plan['title'])}", "",
           "**Status: PROPOSED — human approval required before implementation.**", "",
           f"Mode: {plan['mode']} | Architecture: {cell(plan['architecture'])} | Scaffold: {cell(plan['scaffold'])}", "",
           f"Goal: {cell(plan['goal'])}", "",
           "## Current architecture (observed / evidence gaps)", "", *diagram(plan["current"]),
           "## Proposed architecture (not implemented)", "", *diagram(plan["target"]),
           "## Measured BEFORE inventory", "", f"Snapshot: `{cell(before['snapshot'])}`", "",
           f"Scope: {cell(before['scope'])}. This is not a behavior or acceptance result.", "",
           *table(["Measure", "Before"], [(k, metrics[k]) for k in ("scanned_files", "scanned_text_lines", "raw_blocking_findings", "effective_blocking_findings")]),
           *chart("Measured raw blocking findings by rule", metrics["raw_by_rule"]),
           *table(["Largest scanned files", "Lines"], [(x["path"], x["lines"]) for x in metrics["largest_files"]]),
           "## Skill discovery (performed before planning)", "",
           f"Status: {plan['skill_discovery']['status']}. {cell(plan['skill_discovery']['summary'])}", "",
           *[f"- Query: {cell(x)}" for x in plan["skill_discovery"]["queries"]], "",
           *table(["Skill", "Source", "Revision", "Selection", "Reason", "Evidence", "Installation recommendation / approval"],
                  [[c[k] for k in ("name", "source", "revision", "decision", "reason", "evidence", "installation")] for c in plan["skill_discovery"]["candidates"]]),
           "## Superpowers / specialist evidence", "",
           *table(["Skill", "Status", "Evidence"], [[s[k] for k in ("skill", "status", "evidence")] for s in plan["superpowers"]]),
           "## Options and constraints", "",
           *table(["Architecture / scaffold option", "Evidence", "Trade-off", "Decision"],
                  [[o[k] for k in ("name", "evidence", "tradeoff", "decision")] for o in plan["options"]]),
           *[f"- Constraint: {cell(x)}" for x in plan["constraints"]], "",
           *[f"- Unknown: {cell(x)}" for x in plan["unknowns"]], "",
           "## Selected architecture / design patterns", "",
           *table(["Pattern", "Source/evidence", "Reason", "Decision"], [[p[k] for k in ("name", "source", "reason", "decision")] for p in plan["patterns"]]),
           *(["## Agent architecture research decisions", "",
              *table(["Track ID", "Candidates considered", "Source/version", "Decision", "Reason / experiment"],
                     [[t[k] for k in ("id", "candidates", "source", "decision", "reason")] for t in plan["agent_research"]])] if plan.get("agent_research") else []),
           "## Reproducible tooling selection", "",
           *table(["ID", "Tool", "Version", "Source", "Operation", "Decision", "Reason"],
                  [[t[k] for k in ("id", "name", "version", "source", "operation", "decision", "reason")] for t in plan["tools"]]),
           "## Planned changes (not executed)", "",
           *chart("Planned changes by qualitative risk", Counter(c["risk"] for c in plan["changes"])),
           *chart("Planned changes by execution method", Counter(c["method"] for c in plan["changes"])),
           *table(["ID", "Change", "Paths", "Risk", "Depends on", "Method / tool IDs", "Reason / manual exception", "Contracts", "Verification", "Rollback"],
                  [(c["id"], c["title"], ", ".join(c["paths"]), c["risk"], ", ".join(c["depends_on"]) or "—", c["method"] + ": " + ", ".join(c["tools"]), c["reason"], ", ".join(c["contracts"]), c["verification"], c["rollback"]) for c in plan["changes"]]),
           "## Behavior preservation", "",
           *table(["ID", "Expected behavior", "Baseline evidence", "Required test"], [[c[k] for k in ("id", "expected", "baseline", "test")] for c in plan["contracts"]]),
           *(testing_section(plan["testing"]) if "testing" in plan else []),
           "## Targets (proposed, unmeasured until after implementation)", "",
           *table(["Metric", "Target", "Verification"], [[t[k] for k in ("metric", "target", "verification")] for t in plan["targets"]]),
           "## Human review", "",
           "- [ ] Review architecture, scope, tool methods, skill installations, risks and unknowns.",
           "- [ ] Approve the exact report before source writes or executing generators.",
           "- [ ] Preserve the BEFORE capture; verify contracts and AFTER metrics under identical measurement scope.", ""]
    if plan.get("design_contract"):
        out.extend(["## Frontend design contract", "",
                    *table(["Field", "Approved proposal"], plan["design_contract"].items())])
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("before", type=Path)
    args = parser.parse_args()
    try:
        report = render(json.loads(args.plan.read_text()), json.loads(args.before.read_text()))
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        print(f"Invalid report inputs: {exc}", file=sys.stderr)
        return 2
    print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
