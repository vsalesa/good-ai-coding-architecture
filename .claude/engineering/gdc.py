"""Balanced deterministic dispatch for exact registered operations.

Shell classification does not execute or interpret commands. Explicit --invoke
uses only registered capability adapters; no permission grants.
Unclassified calls continue under the existing path, phase and verification gates.
"""
import argparse
import json
from pathlib import Path
import re
import sys

from quality import CONFIG, read_json

SHELL_TOOLS = {"Bash", "exec_command", "shell_command"}
# Deliberately narrow lexical grammar: no shell expansion, quoting, redirects,
# pipelines, assignment, globbing, subshells or line continuation.
LITERAL = re.compile(r"[A-Za-z0-9_./:+,@%=-]+\Z")


def configuration(policy):
    mode = policy.get("deterministic_dispatch", "enforce")
    if mode not in ("observe", "enforce", "off"):
        raise ValueError("deterministic_dispatch must be observe, enforce or off")
    return mode


def capability_mode(policy, capability):
    mode = configuration(policy)
    overrides = policy.get("deterministic_capabilities", {})
    if not isinstance(overrides, dict) or any(value not in ("observe", "enforce", "off") for value in overrides.values()):
        raise ValueError("Invalid deterministic capability policy")
    # A capability cannot silently weaken global enforcement.
    if mode == "enforce" and overrides.get(capability, mode) != "enforce":
        raise ValueError("Capability override cannot weaken global enforcement")
    return mode if mode == "off" else overrides.get(capability, mode)


def literal_argv(value):
    if not isinstance(value, str) or not value.strip() or "\n" in value or "\r" in value:
        return None
    if any(ch.isspace() and ch not in " \t" for ch in value):
        return None
    parts = value.split()
    if not all(LITERAL.fullmatch(part) for part in parts) or "=" in parts[0]:
        return None
    return parts


def gcr_context_action(rest):
    """True for `context`, optionally preceded by the documented project-local global options."""
    while len(rest) >= 2 and rest[0] in ("--root", "--skills-root"):
        value = rest[1]
        local = (value in (".", "./") if rest[0] == "--root" else
                 not value.startswith(("-", "/")) and ".." not in Path(value).parts and ":" not in value)
        if not local:
            return False
        rest = rest[2:]
    return bool(rest) and rest[0] == "context"


def resolve(root, policy, event):
    """Classify a recognized shell invocation without attempting execution."""
    mode = configuration(policy)
    tool = event.get("tool_name")
    result = {"mode": mode, "classification": "UNCLASSIFIED", "action": "CONTINUE",
              "reason": "Unknown or non-equivalent call; existing workflow gates still apply.",
              "authorization": False, "registered_ids": []}
    if not policy.get("require_workflow", False) or mode == "off":
        return {**result, "classification": "DISABLED", "reason": "Strict dispatch is disabled."}
    if tool not in SHELL_TOOLS:
        return result
    payload = event.get("tool_input")
    if not isinstance(payload, dict):
        return result
    if payload.get("env") or payload.get("shell"):
        return result  # host-specific execution overrides are not equivalent
    argv = literal_argv(payload.get("command", payload.get("cmd")))
    cwd = payload.get("workdir", event.get("cwd"))
    if not argv or not isinstance(cwd, str) or not Path(cwd).is_absolute() or Path(cwd).resolve() != root.resolve():
        return result
    ops = [r["id"] for r in policy.get("operations", [])
           if r.get("kind", "command") == "command" and r.get("argv") == argv]
    checks = [r["id"] for r in policy.get("commands", [])
              if r.get("kind", "command") == "command" and r.get("argv") == argv]
    if len(set(ops)) > 1:
        return {**result, "classification": "AMBIGUOUS_OPERATION",
                "registered_ids": sorted(set(ops)),
                "action": "REDIRECT" if mode == "enforce" else "CONTINUE",
                "reason": "Multiple registered operations share argv. Resolve the approved operation explicitly through workflow.py."}
    if ops and checks:
        return {**result, "classification": "AMBIGUOUS", "registered_ids": sorted(set(ops + checks)),
                "action": "REDIRECT" if mode == "enforce" else "CONTINUE",
                "reason": "Registered as both check and operation; resolve explicitly through workflow.py."}
    if ops:
        return {**result, "classification": "DETERMINISTIC_OPERATION", "registered_ids": sorted(set(ops)),
                "action": "REDIRECT" if mode == "enforce" else "CONTINUE",
                "reason": "Exact registered operation. Use workflow.py status and apply for the approved active slice; never execute directly."}
    if checks:
        return {**result, "classification": "DETERMINISTIC_CHECK", "registered_ids": sorted(set(checks)),
                "reason": "Exact registered check. Exploratory execution is allowed, but only workflow verification creates acceptance evidence."}
    # Recognize the explicit gateway itself without granting permissions.
    if (len(argv) == 3 and argv[0] in ("python", "python3")
            and argv[1] in (".claude/engineering/gdc.py", "./.claude/engineering/gdc.py")
            and argv[2] in ("--describe", "--report")):
        return {**result, "classification": "GDC_INTROSPECTION",
                "reason": "Registered gateway introspection; existing gates still apply."}
    # Exact workflow repair calls must use the independently verified adapter.
    if (len(argv) == 5 and argv[0] in ("python", "python3")
            and argv[1] in (".claude/engineering/workflow.py", "./.claude/engineering/workflow.py")
            and argv[2] == "repair"
            and ((argv[3] == "--syntax" and re.fullmatch(r"[0-9a-f]{64}", argv[4]))
                 or (argv[3] == "--patch" and not Path(argv[4]).is_absolute()
                     and ".." not in Path(argv[4]).parts and Path(argv[4]).suffix == ".json"
                     and not argv[4].startswith("-") and ":" not in argv[4]))):
        selected = capability_mode(policy, "workflow.repair")
        return {**result, "classification": "DIRECT_WORKFLOW_REPAIR",
                "action": "REDIRECT" if selected == "enforce" else "CONTINUE",
                "reason": "Use GDC workflow.repair with syntax_sha or project-relative patch_file; existing workflow approval and repair limits still apply."}
    # Exact canonical GCR context invocations are recognized separately.
    # Do not redirect arbitrary GCR flags, alternative roots or shell syntax.
    if (len(argv) >= 3 and argv[0] in ("python", "python3")
            and argv[1] in (".claude/engineering/gcr.py", "./.claude/engineering/gcr.py")
            and gcr_context_action(argv[2:])):
        selected = capability_mode(policy, "gcr.context")
        mandatory = policy.get("deterministic_capabilities", {}).get("gcr.context") == "enforce"
        return {**result, "classification": "DIRECT_GCR_CONTEXT",
                "action": "REDIRECT" if selected == "enforce" and mandatory else "CONTINUE",
                "reason": "Use GDC gcr.context for independently validated retrieval; direct CLI is advisory unless explicitly mandatory."}
    return result


def report(root):
    counts = {}
    for path in (root / ".hms-state").glob("*.json"):
        try:
            state = read_json(path, {})
        except (OSError, ValueError):
            continue
        dispatch = state.get("deterministic_dispatch", {}) if isinstance(state, dict) else {}
        if not isinstance(dispatch, dict):
            continue
        for key, count in dispatch.items():
            if isinstance(key, str) and type(count) is int and count >= 0:
                counts[key] = counts.get(key, 0) + count
    return {"observed_attempts": sum(counts.values()), "counts": dict(sorted(counts.items())),
            "notice": "Observed hook classifications only, not tool execution, complete coverage or authorization."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--report", action="store_true", help="Aggregate local dispatch observations")
    modes.add_argument("--describe", action="store_true", help="Describe versioned capability contracts")
    modes.add_argument("--invoke", action="store_true", help="Invoke a registered capability from JSON stdin")
    modes.add_argument("--checkpoint", action="store_true", help="Invoke a pure graph with a verified durable checkpoint")
    modes.add_argument("--inspect-lock", action="store_true", help="Diagnose a checkpoint lock from JSON stdin without modifying it")
    args = parser.parse_args()
    root = args.root.resolve()
    try:
        if args.describe or args.invoke or args.checkpoint or args.inspect_lock:
            import gdc_contracts as contracts
            if args.describe:
                result = contracts.describe(root)
            else:
                try:
                    raw = sys.stdin.read(contracts.MAX_REQUEST + 1)
                    if len(raw) > contracts.MAX_REQUEST:
                        raise ValueError("Capability request exceeds size limit")
                    request = contracts.strict_json(raw)
                except (ValueError, RecursionError):
                    result = contracts.outcome(None, "BLOCKED", "Malformed or oversized JSON capability request.")
                else:
                    if args.inspect_lock:
                        result = {**contracts.inspect_checkpoint_lock(root, request), "authorization": False}
                    else:
                        result = contracts.invoke_checkpointed(root, request) if args.checkpoint else contracts.invoke(root, request)
            print(json.dumps(result, indent=2))
            return 0 if args.describe or result["status"] in ("DETERMINISTIC", "UNLOCKED") else 2
        result = report(root) if args.report else resolve(root, read_json(root / CONFIG / "policy.json"), json.load(sys.stdin))
        print(json.dumps(result, indent=2))
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        print(json.dumps({"action": "ERROR", "reason": str(exc), "authorization": False}))
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
