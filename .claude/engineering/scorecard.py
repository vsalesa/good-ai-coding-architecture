"""Read-only, evidence-based before/after inventory for architectural rework."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

from quality import CONFIG, assess, files, read_json, snapshot

FORMAT = 1
SCOPE_FIELDS = ("policy", "validator", "scorecard", "root_gitignore")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def configuration(root):
    core = root / CONFIG
    paths = {
        "policy": core / "policy.json",
        "validator": core / "quality.py",
        "scorecard": Path(__file__).resolve(),
        "baseline": core / "baseline.json",
        "decision": core / "decision.json",
        "root_gitignore": root / ".gitignore",
    }
    return {name: digest(path) for name, path in paths.items()}


def capture(root):
    policy = read_json(root / CONFIG / "policy.json")
    config = configuration(root)
    start = snapshot(root, policy)
    audit = assess(root, "audit")
    inventory = {}
    extensions = Counter()
    for path in files(root, policy):
        data = path.read_bytes()
        inventory[path.relative_to(root).as_posix()] = {
            "sha256": hashlib.sha256(data).hexdigest(),
            "lines": len(data.decode("utf-8").splitlines()),
        }
        extensions[path.suffix.lower()] += 1
    # A moving checkout is not reliable evidence; repeat on a stable worktree.
    if snapshot(root, policy) != start or audit["snapshot"] != start or configuration(root) != config:
        raise ValueError("Source or governance changed during capture; repeat on a stable worktree.")
    raw = Counter(v["rule"] for v in audit["findings"] if v["blocking"])
    review = Counter(v["rule"] for v in audit["findings"] if not v["blocking"])
    return {
        "format": FORMAT,
        "status": "CAPTURED",
        "scope": "starter inventory; no lint/test/build or behavioural checks executed",
        "snapshot": start,
        "configuration": config,
        "inventory": inventory,
        "metrics": {
            "scanned_files": len(inventory),
            "scanned_text_lines": sum(v["lines"] for v in inventory.values()),
            "files_by_extension": dict(sorted(extensions.items())),
            "raw_blocking_findings": sum(raw.values()),
            "raw_by_rule": dict(sorted(raw.items())),
            "effective_blocking_findings": len(audit["blocking"]),
            "review_findings": dict(sorted(review.items())),
            "largest_files": sorted(
                [{"path": p, "lines": v["lines"]} for p, v in inventory.items()],
                key=lambda v: (-v["lines"], v["path"]),
            )[:10],
        },
        "findings": audit["findings"],
    }


def validate(report):
    if report["format"] != FORMAT or report["status"] != "CAPTURED":
        raise ValueError("Unsupported or incomplete scorecard capture")
    for key in (*SCOPE_FIELDS, "baseline", "decision"):
        report["configuration"][key]
    if not isinstance(report["inventory"], dict) or not isinstance(report["findings"], list):
        raise ValueError("Invalid inventory or findings")
    for item in report["findings"]:
        if not isinstance(item["blocking"], bool):
            raise ValueError("Invalid finding severity")
        for key in ("rule", "fingerprint", "path"):
            if not isinstance(item[key], str):
                raise ValueError("Invalid finding identity")
    for item in report["inventory"].values():
        if type(item["lines"]) is not int or item["lines"] < 0 or not isinstance(item["sha256"], str):
            raise ValueError("Invalid inventory entry")
    metrics = report["metrics"]
    if metrics["scanned_files"] != len(report["inventory"]):
        raise ValueError("Inconsistent file count")
    if metrics["scanned_text_lines"] != sum(v["lines"] for v in report["inventory"].values()):
        raise ValueError("Inconsistent line count")
    raw = Counter(v["rule"] for v in report["findings"] if v["blocking"])
    if metrics["raw_by_rule"] != dict(raw) or metrics["raw_blocking_findings"] != sum(raw.values()):
        raise ValueError("Inconsistent blocking finding counts")
    effective = metrics["effective_blocking_findings"]
    if type(effective) is not int or not 0 <= effective <= sum(raw.values()):
        raise ValueError("Invalid effective blocking count")


def fingerprint_counts(report):
    return Counter((v["rule"], v["fingerprint"], v["path"])
                   for v in report["findings"] if v["blocking"])


def finding_delta(before, after):
    return [{"rule": k[0], "fingerprint": k[1], "path": k[2], "count": n}
            for k, n in sorted((after - before).items())]


def file_delta(before, after):
    old, new = before["inventory"], after["inventory"]
    return {
        "added": sorted(new.keys() - old.keys()),
        "removed": sorted(old.keys() - new.keys()),
        "changed": sorted(p for p in old.keys() & new.keys() if old[p] != new[p]),
    }


def compare(before, after):
    validate(before)
    validate(after)
    changed_scope = [k for k in SCOPE_FIELDS
                     if before["configuration"][k] != after["configuration"][k]]
    baseline_changed = before["configuration"]["baseline"] != after["configuration"]["baseline"]
    decision_changed = before["configuration"]["decision"] != after["configuration"]["decision"]
    result = {
        "status": "NOT_COMPARABLE" if changed_scope else "COMPARABLE",
        "before_snapshot": before["snapshot"],
        "after_snapshot": after["snapshot"],
        "scope_changes": changed_scope,
        "baseline_changed": baseline_changed,
        "decision_changed": decision_changed,
        "acceptance": "NOT_EVALUATED",
        "file_changes": file_delta(before, after),
        "notices": [
            "Review added, removed and moved files; path-based fingerprints cannot prove that debt was fixed.",
            "Size and finding counts are signals, not semantic quality, behaviour parity or acceptance.",
            "Run the same stack-native checks and approved characterization tests before/after.",
        ],
    }
    if changed_scope:
        result["notices"].append("Repeat both captures with the same reviewed measurement scope; no numerical improvement is claimed.")
        return result

    b, a = before["metrics"], after["metrics"]
    old, new = fingerprint_counts(before), fingerprint_counts(after)
    added = finding_delta(old, new)
    removed = finding_delta(new, old)
    result["metrics"] = {
        name: {"before": b[name], "after": a[name], "delta": a[name] - b[name]}
        for name in ("scanned_files", "scanned_text_lines", "raw_blocking_findings")
    }
    result["raw_by_rule"] = {
        name: {"before": b["raw_by_rule"].get(name, 0), "after": a["raw_by_rule"].get(name, 0),
               "delta": a["raw_by_rule"].get(name, 0) - b["raw_by_rule"].get(name, 0)}
        for name in sorted(set(b["raw_by_rule"]) | set(a["raw_by_rule"]))
    }
    result["added_raw_findings"] = added
    result["removed_raw_findings"] = removed
    result["new_raw_findings"] = sum(x["count"] for x in added)
    if baseline_changed:
        result["notices"].append("Debt baseline changed; effective blocking counts are not compared. Raw findings remain comparable.")
    else:
        key = "effective_blocking_findings"
        result["metrics"][key] = {"before": b[key], "after": a[key], "delta": a[key] - b[key]}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("capture")
    comparison = commands.add_parser("compare")
    comparison.add_argument("before", type=Path)
    comparison.add_argument("after", type=Path)
    comparison.add_argument("--reject-new-findings", action="store_true",
                            help="Nonzero exit if raw blocking fingerprints were added")
    args = parser.parse_args()
    try:
        if args.action == "capture":
            report = capture(args.root.resolve())
            exit_code = 0
        else:
            report = compare(read_json(args.before), read_json(args.after))
            noncomparable = report["status"] != "COMPARABLE"
            regression = args.reject_new_findings and report.get("new_raw_findings", 0) > 0
            exit_code = 2 if noncomparable else int(regression)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        report = {"status": "ERROR", "reason": str(exc), "acceptance": "NOT_EVALUATED"}
        exit_code = 2
    print(json.dumps(report, indent=2))
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
