"""Installer profile and portable callback contract tests; no model/API required."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

KIT = Path(__file__).resolve().parents[1]
PROFILES = json.loads((KIT / "harnesses.json").read_text())["profiles"]
sys.path.insert(0, str(KIT))
from install import OWNER_ONLY_SKILLS

class HarnessTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.core = self.root / ".claude/engineering"

    def install(self, *args):
        return subprocess.run([sys.executable, str(KIT/"install.py"), "--target", str(self.root), *args],
                              capture_output=True, text=True, check=True)

    def test_every_profile_has_all_skills_and_valid_references(self):
        self.install("--harness", "all")
        for spec in PROFILES.values():
            skills = self.root / spec["skills"]
            self.assertEqual({p.parent.name for p in skills.glob("*/SKILL.md")},
                             {p.parent.name for p in (KIT / ".claude/skills").glob("*/SKILL.md")}
                             - OWNER_ONLY_SKILLS)
            self.assertIn("good-ai-coding-architecture", (self.root/spec["instructions"]).read_text())
            router = (skills / "good-ai-coding-architecture/SKILL.md").read_text()
            self.assertIn("workflow.py contract", router)
            self.assertIn("repair --patch", router)
            self.assertIn("plan_contract", router)
            for path in skills.glob("*/SKILL.md"):
                for relative in re.findall(r"\]\((\.\./[^)]+)\)", path.read_text()):
                    self.assertTrue((path.parent / relative).resolve().is_file(), str(path) + ": " + relative)
        self.assertFalse((self.root/".claude/settings.json").exists())
        self.assertFalse((self.root/".codex/hooks.json").exists())

    def test_dry_run_and_generic_custom_paths(self):
        args = ("--harness", "generic", "--skills-path", "custom/skills",
                "--instructions-path", "CUSTOM.md")
        self.install(*args, "--dry-run")
        self.assertFalse(list(self.root.iterdir()))
        self.install(*args)
        self.assertTrue((self.root/"custom/skills/good-ai-coding-architecture/SKILL.md").exists())
        self.assertIn("custom/skills/good-ai-coding-architecture/SKILL.md", (self.root/"CUSTOM.md").read_text())

    def test_optional_independent_ci_is_conflict_safe(self):
        self.install("--harness", "generic")
        workflow = self.root / ".github/workflows/architecture-gate.yml"
        self.assertFalse(workflow.exists())
        self.install("--harness", "generic", "--github-ci")
        self.assertIn("quality.py check", workflow.read_text())
        self.assertIn("persist-credentials: false", workflow.read_text())
        workflow.write_text("# human workflow")
        result = subprocess.run([sys.executable, str(KIT/"install.py"), "--target", str(self.root),
                                 "--harness", "generic", "--github-ci"], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(workflow.read_text(), "# human workflow")

    def test_add_profile_preserves_approved_policy_and_instructions(self):
        self.install("--harness", "claude")
        decision = self.core/"decision.json"
        decision.write_text('{"status":"approved","architecture":"modular","scaffold":"retain","approved_by":"human"}')
        original = decision.read_bytes()
        (self.root/"AGENTS.md").write_text("Human instructions.\n")
        self.install("--harness", "codex")
        self.assertEqual(decision.read_bytes(), original)
        self.assertTrue((self.root/"AGENTS.md").read_text().startswith("Human instructions."))
        self.install("--harness", "codex")
        self.assertEqual((self.root/"AGENTS.md").read_text().count("<!-- good-ai-coding-architecture -->"), 1)

    def test_distinct_native_configs_and_codex_payload(self):
        self.install("--harness", "all", "--enable-hooks")
        claude = json.loads((self.root/".claude/settings.json").read_text())["hooks"]
        codex = json.loads((self.root/".codex/hooks.json").read_text())["hooks"]
        self.assertIn("TaskCompleted", claude)
        self.assertNotIn("TaskCompleted", codex)
        self.assertIn("apply_patch", codex["PostToolUse"][0]["matcher"])
        self.assertIn("GAICA_HARNESS=codex", codex["SessionStart"][0]["hooks"][0]["command"])
        for event in ("SessionStart", "PreCompact"):
            result = subprocess.run([sys.executable, str(self.core/"hooks.py")],
                input=json.dumps({"hook_event_name": event, "cwd":str(self.root),"session_id":"fixture"}),
                capture_output=True, text=True, env={**os.environ,"GAICA_HARNESS":"codex","GAICA_PROJECT_DIR":str(self.root)})
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIsInstance(json.loads(result.stdout), dict)

    def test_claude_install_allows_routine_controller_commands_but_never_the_human_only_ones(self):
        import install
        self.install("--harness", "claude", "--enable-hooks")
        self.install("--harness", "claude", "--enable-hooks")  # idempotent
        allow = json.loads((self.root / ".claude/settings.json").read_text())["permissions"]["allow"]
        self.assertEqual(len(allow), len(set(allow)))
        self.assertIn("Bash(python3 .claude/engineering/workflow.py status:*)", allow)
        for action in install.HUMAN_ONLY:
            self.assertFalse([r for r in allow if f"workflow.py {action}" in r], action)
        self.assertEqual(set(), set(install.HUMAN_ONLY) & set(install.CONTROLLER_ALLOW))

    def test_claude_selection_probe_is_content_free_and_idempotent(self):
        self.install("--harness", "all", "--enable-hooks")
        self.install("--harness", "claude", "--enable-hooks")
        hooks = json.loads((self.root / ".claude/settings.json").read_text())["hooks"]
        for event in ("PreToolUse", "PostToolUse", "PostToolUseFailure"):
            probe = [g for g in hooks[event] if g.get("matcher") == "AskUserQuestion"]
            self.assertEqual(len(probe), 1)
        codex = json.loads((self.root / ".codex/hooks.json").read_text())["hooks"]
        self.assertNotIn("AskUserQuestion", json.dumps(codex))
        cmd = [sys.executable, str(self.core / "selection_probe.py")]
        for event, call in (("PreToolUse","a"), ("PreToolUse","a"), ("PostToolUse","a"),
                            ("PreToolUse","b"), ("PostToolUseFailure","b"), ("PreToolUse","c")):
            subprocess.run(cmd, input=json.dumps({"hook_event_name":event,"session_id":"private",
                "tool_name":"AskUserQuestion","tool_use_id":call,"tool_input":{"question":"secret"},
                "tool_response":"private answer","error":"private error"}), text=True, check=True)
        result = json.loads(subprocess.check_output(cmd + ["--report"], text=True))
        self.assertEqual((result["calls_observed"],result["attempts"],result["returns"],
                          result["failures"],result["without_terminal_event"]), (3,3,1,1,1))
        markers = list((self.root / ".hms-state/native-selection").glob("*"))
        self.assertEqual(len(markers),5)
        self.assertTrue(all(not p.read_bytes() and "private" not in p.name for p in markers))

    def test_native_selection_reminder_by_surface(self):
        self.install("--harness", "all", "--enable-hooks")
        expected = {"claude": "AskUserQuestion", "codex": "request_user_input",
                    "copilot": "ask_user", "copilot-cli": "ask_user",
                    "copilot-vscode": "vscode/askQuestions", "copilot-sdk": "ask_user",
                    "gemini": "ask_user", "opencode": "question", "cursor": "AskQuestion",
                    "generic": "host-advertised interactive tool"}
        registry = json.loads((self.core / "native_capabilities.json").read_text())["profiles"]
        self.assertTrue(set(PROFILES) <= set(registry))
        for host, selected in expected.items():
            result = subprocess.run([sys.executable, str(self.core / "hooks.py")],
                input=json.dumps({"hook_event_name": "UserPromptSubmit", "session_id": host, "prompt": "Choose architecture"}),
                capture_output=True, text=True, check=True,
                env={**os.environ, "GAICA_HARNESS": host, "GAICA_PROJECT_DIR": str(self.root)})
            context = json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]
            self.assertIn(f"Native tools ({host}): selection={selected}", context)
            self.assertIn("final sealed approval", context)
            self.assertIn("if advertised and permitted", context)
            if host != "claude":
                self.assertNotIn("AskUserQuestion", context)
            if host == "codex":
                self.assertIn("mandatory blockers", context)
            if host == "copilot-cli":
                self.assertIn("--no-ask-user", context)
        for host in PROFILES:
            instruction = (self.root / PROFILES[host]["instructions"]).read_text()
            router = (self.root / PROFILES[host]["skills"] / "good-ai-coding-architecture/SKILL.md").read_text()
            for content in (instruction, router):
                self.assertIn("Copilot CLI/SDK `ask_user`", content)
                self.assertIn("vscode/askQuestions", content)
                self.assertIn("native_capabilities.json", content)

    def test_portable_bridge_native_selection_and_fallback(self):
        self.install("--harness", "all")
        for host, expected in (("gemini", "ask_user"), ("copilot-cli", "ask_user"),
                               ("copilot-vscode", "vscode/askQuestions"),
                               ("opencode", "question"), ("unknown", "host-advertised interactive tool")):
            response = self.bridge("prompt", harness=host, session_id=host)
            self.assertEqual(response["decision"], "continue")
            self.assertIn("selection=" + expected, response["message"])
            self.assertIn("stop dependent work", response["message"])

    def test_native_capabilities_cli_and_unknown_surface(self):
        self.install("--harness", "generic")
        cmd = [sys.executable, str(self.core / "harness_capabilities.py")]
        result = json.loads(subprocess.check_output(cmd + ["--harness", "copilot-cli"], text=True))
        self.assertEqual(result["selection"], ["ask_user"])
        self.assertIn("run_program", result["other"])
        self.assertIn("task", result["delegation"])
        unknown = json.loads(subprocess.check_output(cmd + ["--harness", "unknown"], text=True))
        self.assertEqual(unknown["profile"], "generic")
        self.assertEqual(unknown["selection"], [])

    def bridge(self, event, **data):
        result = subprocess.run([sys.executable, str(self.core/"harness_api.py")],
            input=json.dumps({"event":event,"session_id":"portable-fixture", **data}),
            capture_output=True, text=True, check=True)
        return json.loads(result.stdout)

    def test_portable_bridge_denial_and_rework(self):
        self.install("--harness", "generic")
        policy = json.loads((self.core/"policy.json").read_text())
        policy["require_workflow"] = False  # legacy bridge contract
        (self.core/"policy.json").write_text(json.dumps(policy))
        self.assertEqual(self.bridge("start")["decision"], "continue")
        self.assertEqual(self.bridge("pre_tool", tool_name="Write",
            tool_input={"file_path":"page.html","content":"<style>p{color:red}</style>"})["decision"], "deny")
        report = self.root / "fixture-report.md"
        report.write_text("<!-- GAICA-PREIMPLEMENTATION-REPORT v1 -->\nFixture only")
        (self.core/"decision.json").write_text(json.dumps({"status":"approved","architecture":"modular","scaffold":"retain","approved_by":"fixture","report_path":report.name,"report_sha256":hashlib.sha256(report.read_bytes()).hexdigest()}))
        f = self.root/"page.html"
        f.write_text('<button style="color:red">Save</button>')
        self.assertEqual(self.bridge("post_tool", tool_name="Bash")["decision"], "rework")
        self.assertEqual(self.bridge("stop")["decision"], "rework")
        f.write_text('<button class="save">{{ save_label }}</button>')
        self.assertEqual(self.bridge("stop")["decision"], "continue")

if __name__ == "__main__":
    unittest.main()
