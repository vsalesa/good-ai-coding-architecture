"""Derive an independent expectation from externally reviewed GAICA artifacts.

The review record is a trust input held by the operator. This module does not
approve a task, authenticate the reviewer, inspect a live checkout, or sign
evidence. Never construct the review record from untrusted agent state alone.
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys

from design_contract import CHECK_CATEGORIES, validate_checks
from evidence_attestation import (MAX_JSON_BYTES, bounded_read, fields, fingerprint,
                                  load_json, require, sha256, validate_expectation)
from workflow_catalog import digest
from tool_operations import validate as validate_command

POLICY_PATH = ".claude/engineering/policy.json"


def reviewed_artifacts(review, bundle_bytes, policy_bytes, inventory_bytes):
    fields(review, ("task", "bundle_sha256", "inventory_sha256", "runner",
                    "public_key_sha256"), "operator review")
    for field in ("bundle_sha256", "inventory_sha256", "public_key_sha256"):
        require(fingerprint(review[field]), "Invalid reviewed fingerprint: " + field)
    require(sha256(bundle_bytes) == review["bundle_sha256"], "Sealed bundle differs from operator review")
    bundle = load_json(bundle_bytes)
    require(isinstance(bundle, dict) and bundle.get("task") == review["task"],
            "Reviewed task mismatch")
    governance = bundle.get("governance")
    require(isinstance(governance, dict) and governance.get(POLICY_PATH) == sha256(policy_bytes),
            "Policy differs from sealed governance")
    policy = load_json(policy_bytes)
    inventory = load_json(inventory_bytes)
    require(isinstance(inventory, dict)
            and all(isinstance(k, str) and k and isinstance(v, str) and v for k, v in inventory.items()),
            "Invalid independently captured inventory")
    require(digest(inventory) == review["inventory_sha256"], "Inventory differs from operator review")
    return bundle, policy


def approved_commands(policy):
    require(isinstance(policy, dict) and isinstance(policy.get("commands"), list), "Invalid command policy")
    commands = {}
    for row in policy["commands"]:
        require(isinstance(row, dict) and isinstance(row.get("id"), str) and row["id"]
                and row["id"] not in commands, "Invalid or duplicate approved command ID")
        require(row.get("kind", "command") == "command", "Expected verification command")
        validate_command(row)
        commands[row["id"]] = row
    return commands


def metric_checks(plan, policy):
    """First adapter: complete quantitative frontend contract, no silent omissions."""
    pool = approved_commands(policy)
    validate_checks(plan, policy)
    contract = plan.get("design_contract")
    require(isinstance(contract, dict), "Quantitative design contract required")
    criteria = contract.get("metric_criteria")
    provenance = contract.get("collector_provenance")
    require(isinstance(criteria, dict) and isinstance(provenance, dict),
            "Metric criteria and pinned collectors required for independent acceptance")
    checks = {}
    for category in CHECK_CATEGORIES:
        mapped = set(contract["verification_checks"][category])
        require(set(criteria[category]) == mapped,
                "Every mapped check must have quantitative criteria: " + category)
        for key in sorted(mapped):
            # One command emits one exact set of metrics. If reused across
            # categories it must have the same acceptance rules everywhere.
            rules = sorted(deepcopy(criteria[category][key]), key=lambda r: r["id"])
            row = {"command_sha256": digest(pool[key]),
                   "collector_sha256": provenance[key]["sha256"], "criteria": rules}
            require(key not in checks or checks[key] == row,
                    "Inconsistent repeated check criteria: " + key)
            checks[key] = row
    return checks


def build_template(review, bundle_bytes, policy_bytes, inventory_bytes):
    bundle, policy = reviewed_artifacts(review, bundle_bytes, policy_bytes, inventory_bytes)
    checks = metric_checks(bundle["plan"], policy)
    template = {"schema_version": 1,
                "context": {k: review[k] for k in ("task", "bundle_sha256", "inventory_sha256", "runner")},
                "public_key_sha256": review["public_key_sha256"], "checks": checks}
    # Validate the challenge-free template using the same acceptance schema.
    validate_expectation({**template, "context": {**template["context"], "challenge": "0" * 64}})
    return template


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("review", "bundle", "policy"):
        parser.add_argument("--" + name, required=True, type=Path)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--inventory", type=Path)
    source.add_argument("--snapshot", type=Path, help="Protected immutable artifact directory")
    args = parser.parse_args()
    try:
        review = load_json(bounded_read(args.review, MAX_JSON_BYTES))
        if args.snapshot is not None:
            from trusted_snapshot import verify_snapshot
            inventory = json.dumps(verify_snapshot(args.snapshot, review["inventory_sha256"]),
                                   ensure_ascii=False).encode("utf-8")
        else:
            inventory = bounded_read(args.inventory, MAX_JSON_BYTES)
        template = build_template(review, bounded_read(args.bundle, MAX_JSON_BYTES),
                                  bounded_read(args.policy, MAX_JSON_BYTES), inventory)
        print(json.dumps(template, sort_keys=True))
        return 0
    except (OSError, ValueError, TypeError, KeyError) as error:
        print(json.dumps({"status": "blocked", "reason": str(error)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
