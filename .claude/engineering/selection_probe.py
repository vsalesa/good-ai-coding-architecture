"""Opt-in Claude hook diagnostics; never store question or answer content."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

EVENTS = {"PreToolUse": "attempt", "PostToolUse": "returned",
          "PostToolUseFailure": "failure"}
ROOT = Path(__file__).resolve().parents[2]


def observe(root, event):
    """Record hook observations only; a return is not proof of human consent."""
    kind = EVENTS.get(event.get("hook_event_name"))
    if event.get("tool_name") != "AskUserQuestion" or not kind:
        return
    session, call = event.get("session_id"), event.get("tool_use_id")
    if not all(isinstance(value, str) and value for value in (session, call)):
        return
    key = hashlib.sha256(json.dumps([session, call]).encode()).hexdigest()
    directory = root / ".hms-state/native-selection"
    directory.mkdir(parents=True, exist_ok=True)
    # Empty marker files are idempotent and safe under concurrent callbacks.
    (directory / f"{key}.{kind}").touch()


def report(root):
    directory = root / ".hms-state/native-selection"
    observations = {}
    for path in directory.glob("*"):
        key, _, kind = path.name.partition(".")
        if len(key) == 64 and kind in EVENTS.values() and path.is_file():
            observations.setdefault(key, set()).add(kind)
    return {
        "calls_observed": len(observations),
        "attempts": sum("attempt" in kinds for kinds in observations.values()),
        "returns": sum("returned" in kinds for kinds in observations.values()),
        "failures": sum("failure" in kinds for kinds in observations.values()),
        "without_terminal_event": sum(not kinds & {"returned", "failure"} for kinds in observations.values()),
        "notice": "Local hook observations only. No observation can mean unavailable tool, no invocation, validation rejection or disabled hooks. A return does not prove a human selected an option.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", action="store_true")
    args = parser.parse_args()
    if args.report:
        print(json.dumps(report(ROOT), indent=2))
    else:
        try:
            observe(ROOT, json.load(sys.stdin))
        except (OSError, ValueError, TypeError, AttributeError):
            print("GAICA selection diagnostics unavailable.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
