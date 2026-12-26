"""Independent starter architecture validator. Python 3.10+; no execution of source code."""
from __future__ import annotations

import argparse
import ast
import collections
import fnmatch
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess
import sys

CONFIG = ".claude/engineering"
SKIP_DIRS = {".git", ".claude", ".agents", ".codex", ".gemini", ".cursor", ".opencode", ".hms-state", "__pycache__", "node_modules", ".venv", "vendor", "target", "dist", "build", "coverage"}
SOURCE = {".html", ".htm", ".py", ".js", ".jsx", ".ts", ".tsx", ".css", ".scss", ".vue", ".svelte", ".java", ".kt", ".go", ".rs", ".cs", ".json", ".yaml", ".yml", ".toml"}
def read_json(path: Path, default=None):
    if not path.exists() and default is not None:
        return default
    return json.loads(path.read_text(encoding="utf-8"))

def files(root: Path, policy: dict):
    try:
        out = subprocess.check_output(["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard"], stderr=subprocess.DEVNULL)
        paths = {root / name for name in out.decode("utf-8", errors="surrogateescape").split("\0") if name}
    except (OSError, subprocess.CalledProcessError):
        paths = set(root.rglob("*"))
    for path in sorted(paths):
        relative = path.relative_to(root)
        if any(part in SKIP_DIRS for part in relative.parts):
            continue
        if not path.is_file() or path.is_symlink() or path.suffix.lower() not in SOURCE:
            continue
        if any(fnmatch.fnmatch(relative.as_posix(), x) for x in policy.get("exclude", [])):
            continue
        if path.resolve().is_relative_to(root.resolve()):
            yield path

def finding(rule, path, line, snippet, message, blocking=True):
    key = hashlib.sha256(f"{rule}|{path}|{' '.join(snippet.split())}".encode()).hexdigest()[:24]
    return {"rule":rule, "path":path, "line":line, "fingerprint":key, "message":message, "blocking":blocking}

class HtmlChecks(HTMLParser):
    def __init__(self, path, check_ui=False):
        super().__init__(convert_charrefs=True)
        self.path, self.results, self.check_ui = path, [], check_ui
        self.stack = []
    @staticmethod
    def literal(value):
        # Template interpolation is a marker, not proof of localization.
        return bool(value and value.strip() and not any(marker in value for marker in ("{{", "{%", "${")))
    def handle_endtag(self, tag):
        if tag in self.stack:
            idx = len(self.stack) - 1 - self.stack[::-1].index(tag)
            del self.stack[idx:]
    def handle_data(self, data):
        if self.check_ui and any(tag in {"button","label","option","title","legend"} for tag in self.stack) and self.literal(data):
            self.add("WEB-LITERAL-UI", data.strip(), "Resolve user-facing text through approved content/localization resources.")
    def add(self, rule, value, message):
        self.results.append(finding(rule, self.path, self.getpos()[0], value, message))
    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag not in {"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}:
            self.stack.append(tag)
        for key, value in attrs:
            if self.check_ui and key in {"aria-label","placeholder","title","alt"} and self.literal(value):
                self.add("WEB-LITERAL-UI", f"{key}={value}", "Resolve user-facing or accessibility text through approved resources.")
            if key == "style":
                self.add("WEB-INLINE-STYLE", value or "", "Move styling into the approved stylesheet/design system.")
            if key.startswith("on") and len(key) > 2:
                self.add("WEB-INLINE-EVENT", f"{key}={value}", "Attach behavior in an external module.")
        if tag == "style":
            self.add("WEB-EMBEDDED-CSS", self.get_starttag_text(), "Extract CSS into the source stylesheet.")
        if tag == "script" and not values.get("src"):
            self.add("WEB-EMBEDDED-SCRIPT", self.get_starttag_text(), "Extract script or embedded data into a module/resource.")
    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

def scan_text(path, source, policy):
    results = []
    suffix = Path(path).suffix.lower()
    if suffix in {".html", ".htm"}:
        parser = HtmlChecks(path,policy.get("html_ui_literals",False))
        parser.feed(source)
        parser.close()
        results.extend(parser.results)
    if suffix == ".py":
        try:
            tree = ast.parse(source, filename=path)
        except SyntaxError as exc:
            return [finding("PY-SYNTAX", path, exc.lineno or 1, str(exc), "Fix Python syntax.")]
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                limit = policy.get("review", {}).get("function_lines", 40)
                if (node.end_lineno or node.lineno) - node.lineno + 1 > limit:
                    results.append(finding("REVIEW-FUNCTION-SIZE", path, node.lineno, node.name, "Review cohesion; do not mechanically split.", False))
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
                for boundary in policy.get("python_forbidden_imports", []):
                    if fnmatch.fnmatch(path, boundary["from"]) and any(fnmatch.fnmatch(name, boundary["import"]) for name in names):
                        results.append(finding("PY-BOUNDARY", path, node.lineno, ast.unparse(node), "Use the approved public interface."))
    limit = policy.get("review", {}).get("file_lines", 300)
    if len(source.splitlines()) > limit:
        results.append(finding("REVIEW-FILE-SIZE", path, 1, path, "Review file cohesion and complexity.", False))
    return results

def approved(decision):
    return decision.get("status") == "approved" and all(
        isinstance(decision.get(key), str) and decision[key].strip()
        for key in ("architecture", "scaffold", "approved_by")
    )

def report_digest(root, decision):
    """Read only a project-relative Markdown report; never follow an escaping path."""
    value = decision.get("report_path")
    if not isinstance(value, str) or not value:
        return None
    relative = Path(value)
    if relative.is_absolute() or ".." in relative.parts or relative.suffix.lower() != ".md":
        return None
    path = root / relative
    if not path.resolve().is_relative_to(root.resolve()) or path.is_symlink() or not path.is_file():
        return None
    data = path.read_bytes()
    if not data.startswith(b"<!-- GAICA-PREIMPLEMENTATION-REPORT v1 -->"):
        return None
    return hashlib.sha256(data).hexdigest()


def approval_problem(root, policy, decision):
    if not approved(decision):
        return "Human architecture/scaffolding approval missing."
    if policy.get("require_preimplementation_report", False):
        if policy.get("require_workflow", False):
            from workflow import restore_missing_report
            restore_missing_report(root)  # the report is a rendering of the sealed contract; rebuilt when missing
        actual = report_digest(root, decision)
        if not actual or actual != decision.get("report_sha256"):
            return "Approved preimplementation report missing, invalid or changed. Obtain human review of the exact report."
    if policy.get("require_workflow", False):
        from workflow import approval_problem as workflow_approval
        return workflow_approval(root, decision)
    return None


def snapshot(root, policy):
    digest = hashlib.sha256()
    # Evidence is invalidated even if only reviewer-controlled settings change.
    for name in ("policy.json", "decision.json", "baseline.json", "routes.json", "quality.py"):
        path = root / CONFIG / name
        if path.is_file():
            digest.update(name.encode())
            digest.update(hashlib.sha256(path.read_bytes()).digest())
    if policy.get("require_preimplementation_report", False):
        decision = read_json(root / CONFIG / "decision.json", {})
        digest.update((report_digest(root, decision) or "NO_VALID_REPORT").encode())
    for path in files(root, policy):
        digest.update(path.relative_to(root).as_posix().encode())
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    if policy.get("require_workflow", False):
        from workflow import STATE, dossier_snapshot, governance
        from workflow_scope import inventory
        from workflow_catalog import digest as canonical_digest
        digest.update(canonical_digest(inventory(root, policy)).encode())
        digest.update(dossier_snapshot(root).encode())
        try:
            digest.update(canonical_digest(governance(root)).encode())
        except (OSError, ValueError, TypeError):
            digest.update(b"INVALID_GOVERNANCE")
        if (root / STATE).is_file():
            digest.update(hashlib.sha256((root / STATE).read_bytes()).digest())
    return digest.hexdigest()

def assess(root, action="check", *, workflow_final=True):
    config = root / CONFIG
    policy = read_json(config / "policy.json")
    decision = read_json(config / "decision.json", {})
    baseline = read_json(config / "baseline.json", {})
    findings = []
    for path in files(root, policy):
        findings.extend(scan_text(path.relative_to(root).as_posix(), path.read_text(encoding="utf-8"), policy))
    counts = collections.Counter(v["fingerprint"] for v in findings if v["blocking"])
    seen = collections.Counter()
    blocking = []
    for item in findings:
        if item["blocking"]:
            seen[item["fingerprint"]] += 1
            if item["rule"] == "PY-SYNTAX" or seen[item["fingerprint"]] > baseline.get(item["fingerprint"], 0):
                blocking.append(item)
    problem = approval_problem(root, policy, decision) if action != "audit" else None
    if not problem and action != "audit" and workflow_final and policy.get("require_workflow", False):
        from workflow import completion_problem
        problem = completion_problem(root, policy, decision)
    report = {"scope":"starter checks; configured commands only", "snapshot":snapshot(root, policy), "findings":findings, "counts":dict(counts), "blocking":blocking, "commands":[]}
    if action == "audit":
        report["status"] = "AUDIT"
    elif problem:
        report["status"] = "BLOCKED"
        report["reason"] = problem
    elif blocking:
        report["status"] = "FAIL"
    else:
        status = "PASS"
        for command in policy.get("commands", []):
            try:
                if policy.get("require_workflow", False):
                    from workflow import commands as approved_commands
                    from tool_operations import execute as execute_tool
                    result = execute_tool(root, command, approved_commands(policy, "operations"))
                else:
                    process = subprocess.run(command["argv"], cwd=root, capture_output=True, text=True, timeout=command.get("timeout",120), shell=False)
                    result = {"exit_code": process.returncode, "output": (process.stdout + process.stderr)[-3000:]}
                report["commands"].append({"id": command["id"], **result})
                if result["exit_code"] and status == "PASS":
                    status = "FAIL"
            except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
                status = "VALIDATOR_ERROR"
                report["commands"].append({"id": command["id"], "error": str(exc)})
        if status == "PASS" and policy.get("require_workflow", False):
            from workflow import final_case_problem
            case_problem = final_case_problem(root, decision, report["commands"])
            if case_problem:
                status = "FAIL"
                report["reason"] = case_problem
        if policy.get("require_workflow", False) and snapshot(root, policy) != report["snapshot"]:
            status = "VALIDATOR_ERROR"
            report["reason"] = "Validation modified the inventoried project or workflow; restore and repeat."
        report["status"] = status
    return report

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("action", choices=("audit","check"))
    args = parser.parse_args()
    try:
        report = assess(args.root.resolve(), args.action)
    except Exception as exc:
        report = {"status":"VALIDATOR_ERROR", "reason":str(exc)}
    print(json.dumps(report, indent=2))
    return 0 if report["status"] in {"PASS","AUDIT"} else 1

if __name__ == "__main__":
    sys.exit(main())
