"""Validate frontend design decisions before sealing or executing a plan."""
from workflow_evidence import text

FIELDS = ("revision", "rationale", "token_source", "typography", "spacing",
          "color_roles", "components", "responsive_strategy", "interaction_patterns",
          "accessibility_target", "verification_strategy")

def validate(plan, evaluations):
    candidates = [row for row in evaluations
                  if row["group"] in {"frontend/design_systems", "discovered/design_systems"}]
    if not candidates:
        return
    contract = plan.get("design_contract")
    if not isinstance(contract, dict):
        raise ValueError("Frontend plan requires a design_contract")
    selected = contract.get("candidate_id")
    if not any(row["id"] == selected and row["decision"] == "APPLY" for row in candidates):
        raise ValueError("Design contract must select an evaluated APPLY design system")
    for field in FIELDS:
        text(contract.get(field), "design_contract." + field)
    exceptions = contract.get("exceptions")
    if not isinstance(exceptions, list):
        raise ValueError("Design contract exceptions must be an array")
    for exception in exceptions:
        text(exception, "design exception")

CHECK_CATEGORIES = ("design_tokens", "accessibility", "responsive_layout", "interaction", "visual_regression")


def validate_checks(plan, policy):
    """Require explicit mapping to approved executable checks in implementation slices."""
    contract = plan.get("design_contract")
    if not contract:
        return
    mapping = contract.get("verification_checks")
    if not isinstance(mapping, dict) or set(mapping) != set(CHECK_CATEGORIES):
        raise ValueError("Design contract requires all visual verification categories")
    approved = {row["id"] for row in policy.get("commands", [])}
    scheduled = {identity for step in plan["changes"] for identity in step.get("check_ids", [])}
    for category in CHECK_CATEGORIES:
        ids = mapping[category]
        if (not isinstance(ids, list) or not ids or any(not isinstance(i, str) for i in ids)
                or len(ids) != len(set(ids)) or not set(ids) <= approved & scheduled):
            raise ValueError("Missing approved scheduled design check: " + category)


    criteria = contract.get("metric_criteria")
    if criteria is not None:
        from verification_quality import evaluate
        if not isinstance(criteria, dict) or set(criteria) != set(CHECK_CATEGORIES):
            raise ValueError("Metric criteria must cover all design categories")
        collectors = {row["id"]: row for row in policy.get("commands", [])}
        for category, checks in criteria.items():
            if not isinstance(checks, dict) or not checks or not set(checks) <= set(mapping[category]):
                raise ValueError("Metric criteria must use mapped checks: " + category)
            for identity, rules in checks.items():
                if collectors[identity].get("capture_metrics") is not True:
                    raise ValueError("Metric collector must enable capture_metrics: " + identity)
                if not isinstance(rules, list) or not all(isinstance(rule, dict) for rule in rules):
                    raise ValueError("Invalid metric criteria")
                evaluate(rules, {rule.get("id"): 0 for rule in rules
                                 if isinstance(rule.get("id"), str)})


    provenance = contract.get("collector_provenance")
    if provenance is not None:
        from collector_profiles import validate_entry
        required = {identity for checks in (criteria or {}).values() for identity in checks}
        if not required or not isinstance(provenance, dict) or set(provenance) != required:
            raise ValueError("Collector provenance must cover every metric collector")
        for identity, entry in provenance.items():
            validate_entry(identity, entry)


def verify_collector_files(root, plan, policy):
    """Check declared collector bytes and explicit argv binding; not attestation."""
    from pathlib import Path
    from collector_profiles import verify_entry
    provenance = (plan.get("design_contract") or {}).get("collector_provenance")
    if provenance is None:
        return
    validate_checks(plan, policy)
    root = Path(root).resolve()
    commands = {row["id"]: row for row in policy.get("commands", [])}
    for identity, entry in provenance.items():
        verify_entry(root, identity, entry, commands[identity].get("argv", []))
