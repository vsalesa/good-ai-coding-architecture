"""Portable event bridge. Hosts own the mapping from their events/tools to this protocol."""
import json
import os
from pathlib import Path
import subprocess
import sys

EVENTS = {
    "start": "SessionStart",
    "prompt": "UserPromptSubmit",
    "pre_tool": "PreToolUse",
    "post_tool": "PostToolUse",
    "compact": "PreCompact",
    "stop": "Stop",
    "task_complete": "TaskCompleted",
}

def dispatch(request):
    event = request["event"]
    session = request.get("session_id")
    if event not in EVENTS or not isinstance(session, str) or not session.strip():
        raise ValueError("A recognized event and nonempty stable session_id are required")
    root = Path(__file__).resolve().parents[2]
    payload = {
        "hook_event_name": EVENTS[event],
        "session_id": session,
        "cwd": str(root),
        "prompt": request.get("prompt", ""),
        "tool_name": request.get("tool_name", ""),
        "tool_input": request.get("tool_input", {}),
    }
    # Reuse the same gate and state logic; only translate the wire format.
    result = subprocess.run(
        [sys.executable, str(Path(__file__).with_name("hooks.py"))],
        input=json.dumps(payload), capture_output=True, text=True,
        env={**os.environ, "GAICA_PROJECT_DIR": str(root),
             "GAICA_HARNESS": "generic:" + str(request.get("harness", "custom"))},
    )
    output = result.stdout.strip()
    try:
        response = json.loads(output) if output else {}
    except json.JSONDecodeError:
        response = {"systemMessage": output}
    reason = response.get("reason") or response.get("systemMessage") or result.stderr.strip()
    context = response.get("hookSpecificOutput", {}).get("additionalContext", "")
    if result.returncode:
        # Never interpret a nonzero validator/adapter result as acceptance.
        decision = "deny" if event == "pre_tool" and result.returncode == 2 else "blocked"
    elif response.get("decision") == "block":
        decision = "rework"
    elif event == "post_tool" and context.startswith("Architecture gate:"):
        decision = "rework"
    elif reason.startswith("BLOCKED:"):
        decision = "blocked"
    else:
        decision = "continue"
    return {"decision": decision, "message": reason or context,
            "hook_exit_code": result.returncode, "event": event}

def main():
    try:
        response = dispatch(json.load(sys.stdin))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        response = {"decision": "blocked", "message": str(exc)}
    print(json.dumps(response))

if __name__ == "__main__":
    main()
