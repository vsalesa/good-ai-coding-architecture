"""Exact routing only; no shell rewriting and no assumed permission."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT / ".claude/engineering"))
import gdc
import quality


class GDCTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.policy = {"require_workflow": True,
                       "operations": [{"id":"format", "argv":["ruff","format","."]}],
                       "commands": [{"id":"test","argv":["pytest","-q"]}]}

    def resolve(self, command, **kwargs):
        return gdc.resolve(self.root, self.policy, {"tool_name":"Bash", "cwd":str(self.root),
                           "tool_input":{"command":command, **kwargs}})

    def test_exact_operation_redirects_and_check_remains_usable(self):
        out = self.resolve("ruff format .")
        self.assertEqual((out["classification"], out["action"]), ("DETERMINISTIC_OPERATION","REDIRECT"))
        self.assertFalse(out["authorization"])
        self.assertEqual(self.resolve("pytest -q")["action"], "CONTINUE")
        self.assertEqual(self.resolve("pytest -q")["classification"], "DETERMINISTIC_CHECK")

    def test_unclassified_shell_and_other_locations_keep_existing_gates(self):
        for command in ("ruff format . && echo done", "ruff format *.py", "ruff format '.'",
                        "VAR=x ruff format .", "ruff format .\n", "ruff\u00a0format .", "$(ruff format .)", "git status", "python -c 'print(1)'"):
            self.assertEqual(self.resolve(command)["classification"], "UNCLASSIFIED", command)
        self.assertEqual(self.resolve("ruff format .", workdir="/")["classification"], "UNCLASSIFIED")
        self.assertEqual(self.resolve("ruff format .", env={"PATH":"/tmp"})["classification"], "UNCLASSIFIED")

    def test_documented_direct_gcr_command_is_observed(self):
        # P3.12: the documented compatibility form put global options before "context" and was UNCLASSIFIED.
        command = "python3 .claude/engineering/gcr.py --root . --skills-root .claude/skills/ context --flow audit --query audit"
        self.assertEqual(self.resolve(command)["classification"], "DIRECT_GCR_CONTEXT")
        for other in ("python3 .claude/engineering/gcr.py --root /elsewhere context --flow audit",
                      "python3 .claude/engineering/gcr.py --skills-root ../x context --flow audit",
                      "python3 .claude/engineering/gcr.py --root . stats"):
            self.assertEqual(self.resolve(other)["classification"], "UNCLASSIFIED", other)

    def test_direct_gcr_observation_preserves_registered_operation_precedence(self):
        command = "python .claude/engineering/gcr.py context --flow=audit"
        result = self.resolve(command)
        self.assertEqual(result["classification"], "DIRECT_GCR_CONTEXT")
        self.assertEqual(result["action"], "CONTINUE")
        self.assertFalse(result["authorization"])
        self.policy["operations"].append({"id": "gcr", "argv": command.split()})
        self.assertEqual(self.resolve(command)["action"], "REDIRECT")
        self.assertEqual(self.resolve(command + " && echo done")["classification"], "UNCLASSIFIED")

    def test_observe_off_and_ambiguous_intent(self):
        self.policy["deterministic_dispatch"] = "observe"
        self.assertEqual(self.resolve("ruff format .")["action"], "CONTINUE")
        self.policy["deterministic_dispatch"] = "off"
        self.assertEqual(self.resolve("ruff format .")["classification"], "DISABLED")
        self.policy["deterministic_dispatch"] = "enforce"
        self.policy["commands"].append({"id":"check", "argv":["ruff","format","."]})
        self.assertEqual(self.resolve("ruff format .")["classification"], "AMBIGUOUS")
        self.assertEqual(self.resolve("ruff format .")["action"], "REDIRECT")
        self.policy["deterministic_dispatch"] = "observe"
        self.assertEqual(self.resolve("ruff format .")["action"], "CONTINUE")

    def test_installed_hook_redirects_without_running_command(self):
        subprocess.run([sys.executable,str(KIT/"install.py"),"--target",str(self.root),"--enable-hooks"],
                       check=True,capture_output=True)
        core = self.root / ".claude/engineering"
        p = json.loads((core/"policy.json").read_text())
        p.update(self.policy)
        (core/"policy.json").write_text(json.dumps(p))
        hook = [sys.executable, str(core/"hooks.py")]
        env = {**os.environ,"GAICA_PROJECT_DIR":str(self.root),"GAICA_HARNESS":"claude"}
        def call(event, **kwargs):
            return subprocess.run(hook, input=json.dumps({"hook_event_name":event, "session_id":"fixture",
                "cwd":str(self.root), **kwargs}), text=True, capture_output=True, env=env)
        exact = call("PreToolUse", tool_name="Bash",tool_input={"command":"ruff format ."})
        self.assertEqual(exact.returncode, 2)
        self.assertIn("workflow.py",exact.stderr)
        self.assertEqual(call("PreToolUse",tool_name="Bash",tool_input={"command":"git status"}).returncode,0)
        state = json.loads(next((self.root/".hms-state").glob("*.json")).read_text())
        self.assertEqual(state["deterministic_dispatch"]["DETERMINISTIC_OPERATION:REDIRECT"],1)
        observed = gdc.report(self.root)
        self.assertEqual(observed["observed_attempts"], 2)
        self.assertEqual(observed["counts"]["UNCLASSIFIED:CONTINUE"], 1)
        repair = call("PreToolUse", tool_name="Bash", tool_input={
            "command":"python .claude/engineering/workflow.py repair --patch repair.json"})
        self.assertEqual(repair.returncode, 2)
        self.assertIn("workflow.repair", repair.stderr)
        self.assertEqual(gdc.report(self.root)["counts"]["DIRECT_WORKFLOW_REPAIR:REDIRECT"], 1)


    def test_governance_only_change_changes_snapshot(self):
        subprocess.run([sys.executable,str(KIT/"install.py"),"--target",str(self.root)],
                       check=True,capture_output=True)
        policy = json.loads((self.root/".claude/engineering/policy.json").read_text())
        before = quality.snapshot(self.root, policy)
        with (self.root/".claude/engineering/native_capabilities.json").open("a") as f:
            f.write("\n")
        self.assertNotEqual(before, quality.snapshot(self.root, policy))

    def test_gateway_introspection_is_observed_not_authorized(self):
        for flag in ("--describe", "--report"):
            command = "python .claude/engineering/gdc.py " + flag
            out = self.resolve(command)
            self.assertEqual(out["classification"], "GDC_INTROSPECTION")
            self.assertEqual(out["action"], "CONTINUE")
            self.assertFalse(out["authorization"])
            self.assertEqual(self.resolve(command + " && echo done")["classification"], "UNCLASSIFIED")
            self.assertEqual(self.resolve(command, workdir="/")["classification"], "UNCLASSIFIED")
        self.policy["operations"].append({"id":"describe", "argv":["python",".claude/engineering/gdc.py","--describe"]})
        self.assertEqual(self.resolve("python .claude/engineering/gdc.py --describe")["action"], "REDIRECT")

    def test_exact_workflow_repair_requires_gateway(self):
        prefix = "python .claude/engineering/workflow.py repair "
        for args in ("--syntax " + "a"*64, "--patch repair.json"):
            out = self.resolve(prefix + args)
            self.assertEqual(out["classification"], "DIRECT_WORKFLOW_REPAIR")
            self.assertEqual(out["action"], "REDIRECT")
            self.assertFalse(out["authorization"])
        for args in ("--syntax invalid", "--patch ../repair.json", "--patch /tmp/repair.json",
                     "--patch -repair.json", "--patch repair.json && echo done"):
            self.assertEqual(self.resolve(prefix + args)["classification"], "UNCLASSIFIED")
        self.policy["deterministic_dispatch"] = "observe"
        self.assertEqual(self.resolve(prefix + "--patch repair.json")["action"], "CONTINUE")

    def test_multiple_operation_ids_require_explicit_selection(self):
        self.policy["operations"].append({"id":"other-format", "argv":["ruff","format","."]})
        out = self.resolve("ruff format .")
        self.assertEqual(out["classification"], "AMBIGUOUS_OPERATION")
        self.assertEqual(out["registered_ids"], ["format", "other-format"])
        self.assertEqual(out["action"], "REDIRECT")
        self.assertFalse(out["authorization"])
        self.policy["deterministic_dispatch"] = "observe"
        self.assertEqual(self.resolve("ruff format .")["action"], "CONTINUE")
