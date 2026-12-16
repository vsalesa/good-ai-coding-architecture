"""Validate visual verification receipts against the final project inventory."""
from workflow_catalog import digest
from design_contract import CHECK_CATEGORIES


def validate_receipts(plan, receipts, inventory, approved_commands=None, context=None):
    """Require successful receipts for every mapped check on the final inventory.

    Receipts must originate from the trusted workflow runner, not agent input.
    This validates execution metadata, not the semantic quality of screenshots.
    """
    contract = plan.get("design_contract")
    if not contract:
        return
    mapping = contract["verification_checks"]
    expected = digest(inventory)
    if not isinstance(receipts, list):
        raise ValueError("Visual verification receipts must be a list")
    mapped = {identity for category in CHECK_CATEGORIES for identity in mapping[category]}
    seen = set()
    for row in receipts:
        if not isinstance(row, dict):
            raise ValueError("Invalid visual verification receipt")
        identity = row.get("id")
        if not isinstance(identity, str) or not identity:
            raise ValueError("Invalid visual receipt identity")
        if identity in mapped:
            if identity in seen:
                raise ValueError("Duplicate visual receipt: " + identity)
            seen.add(identity)
            if context is not None and row.get("context_sha256") != digest(context):
                raise ValueError("Visual receipt workflow context mismatch: " + identity)
            if approved_commands is not None:
                if identity not in approved_commands or row.get("command_sha256") != digest(approved_commands[identity]):
                    raise ValueError("Visual receipt command mismatch: " + identity)
    for category in CHECK_CATEGORIES:
        for identity in mapping[category]:
            if not any(
                isinstance(row, dict)
                and row.get("id") == identity
                and type(row.get("exit_code")) is int
                and row["exit_code"] == 0
                and row.get("inventory_sha256") == expected
                for row in receipts
            ):
                raise ValueError(
                    f"Missing current successful visual receipt: {category}/{identity}"
                )


    criteria = contract.get("metric_criteria")
    if criteria is not None:
        from verification_quality import evaluate
        for category, checks in criteria.items():
            for identity, rules in checks.items():
                matching = [row for row in receipts
                            if isinstance(row, dict) and row.get("id") == identity]
                if len(matching) != 1:
                    raise ValueError("Expected unique metric receipt: " + identity)
                row = matching[0]
                results = evaluate(rules, row.get("metrics"))
                failed = [key for key, passed in results.items() if not passed]
                if failed:
                    raise ValueError(f"Metric acceptance failed: {category}/{identity}: {', '.join(failed)}")
