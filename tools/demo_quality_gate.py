"""Run an isolated GAICA approval/rework demonstration without an LLM or network."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

KIT = Path(__file__).resolve().parents[1]
CORE = Path(".claude/engineering")
BAD = '<button style="color:red" onclick="save()">Save</button>\n'
GOOD = '<button class="save">{{ ui.save }}</button>\n'


def python(*args, **kwargs):
    return subprocess.run([sys.executable, *map(str, args)], text=True,
                          capture_output=True, **kwargs)


def require(actual, expected):
    if actual != expected:
        raise RuntimeError(f"Expected {expected!r}, got {actual!r}")


def check(root, expected):
    result = python(root / CORE / "quality.py", "--root", root, "check")
    report = json.loads(result.stdout)
    require(report["status"], expected)
    require(result.returncode, 0 if expected == "PASS" else 1)
    rules = sorted({item["rule"] for item in report.get("blocking", [])})
    details = report.get("reason") or ", ".join(rules)
    print(f"Gate: {report['status']}" + (f" — {details}" if details else ""))
    return report


def callback(root, event, expected, session="demo-1", **payload):
    request = {"event": event, "session_id": session, "harness": "demo", **payload}
    result = python(root / CORE / "harness_api.py", input=json.dumps(request), check=True)
    response = json.loads(result.stdout)
    require(response["decision"], expected)
    print(f"Callback {event}: {response['decision']}")
    return response


def demonstrate(root):
    python(KIT / "install.py", "--target", root, "--harness", "generic", check=True)
    policy_path = root / CORE / "policy.json"
    policy = json.loads(policy_path.read_text())
    policy["require_workflow"] = False  # demonstrate the legacy approval/rework gate in isolation
    policy_path.write_text(json.dumps(policy))
    print("Installed GAICA in a disposable legacy-gate fixture (no live model).")
    callback(root, "start", "continue")
    check(root, "BLOCKED")
    proposal = {"tool_name": "Write", "tool_input": {"file_path": "page.html", "content": BAD}}
    callback(root, "pre_tool", "deny", **proposal)

    # This approval is created only for the temporary demo; never auto-approve a real project.
    decision = {"status": "approved", "mode": "fixture", "architecture": "modular",
                "scaffold": "retain", "approved_by": "demo-fixture"}
    report = root / "fixture-report.md"
    report.write_text("<!-- GAICA-PREIMPLEMENTATION-REPORT v1 -->\nDisposable demo-only marker")
    decision.update(report_path=report.name, report_sha256=hashlib.sha256(report.read_bytes()).hexdigest())
    (root / CORE / "decision.json").write_text(json.dumps(decision), encoding="utf-8")
    print("Demo-only human approval recorded.")
    callback(root, "pre_tool", "deny", **proposal)

    # Simulate a change through an editor or shell that bypassed the direct-write hook.
    (root / "page.html").write_text(BAD, encoding="utf-8")
    callback(root, "post_tool", "rework", tool_name="Bash")
    check(root, "FAIL")
    callback(root, "stop", "rework")
    resumed = callback(root, "start", "continue", session="demo-2")
    if "WEB-INLINE-STYLE" not in resumed["message"]:
        raise RuntimeError("Prior violation was not restored in a fresh session")
    print("New session restored the unresolved violation.")

    # Template and resources are structural test fixtures, not a rendered application.
    (root / "page.html").write_text(GOOD, encoding="utf-8")
    (root / "styles.css").write_text(".save { color: red; }\n", encoding="utf-8")
    (root / "messages.json").write_text('{"save": "Save"}\n', encoding="utf-8")
    callback(root, "stop", "continue", session="demo-2")
    report = check(root, "PASS")
    require(report["commands"], [])
    print("PASS is starter-scope only; no application tests or build were configured.")


def main():
    with tempfile.TemporaryDirectory(prefix="gaica-demo-") as directory:
        demonstrate(Path(directory))
    print("Disposable fixture removed.")


if __name__ == "__main__":
    main()
