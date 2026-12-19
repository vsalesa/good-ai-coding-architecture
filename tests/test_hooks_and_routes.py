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
class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        subprocess.run([sys.executable,str(KIT/"install.py"),"--target",str(self.root),"--enable-hooks"],check=True,capture_output=True)
        self.config = self.root/".claude/engineering"
        policy = json.loads((self.config/"policy.json").read_text())
        policy["require_workflow"] = False  # legacy approval-only hook contract
        (self.config/"policy.json").write_text(json.dumps(policy))

    def hook(self,event, **kwargs):
        data={"hook_event_name":event,"session_id":"fixture","cwd":str(self.root)}
        data.update(kwargs)
        return subprocess.run([sys.executable,str(self.config/"hooks.py")],input=json.dumps(data),capture_output=True,text=True,env={**os.environ,"CLAUDE_PROJECT_DIR":str(self.root)})

    def approve(self):
        report = self.root / "fixture-report.md"
        report.write_text("<!-- GAICA-PREIMPLEMENTATION-REPORT v1 -->\nFixture only")
        (self.config/"decision.json").write_text(json.dumps({"status":"approved","architecture":"modular","scaffold":"retain","approved_by":"fixture","report_path":report.name,"report_sha256":hashlib.sha256(report.read_bytes()).hexdigest()}))

    def test_routes_resolve(self):
        registry=json.loads((self.config/"routes.json").read_text())
        names={p.parent.name for p in (self.root/".claude/skills").glob("*/SKILL.md")}
        routed=set(registry["always_for_code"])|set(registry["triggers"])
        for flow in registry["flows"].values():
            routed.update(flow)
        self.assertEqual(names,routed)
        # Maintainer-only validation tooling stays in the kit and is never installed.
        self.assertTrue((Path(__file__).resolve().parents[1]/".claude/skills/gaica-telemetry-upload/SKILL.md").is_file())
        self.assertNotIn("gaica-telemetry-upload",names)
        for file in (self.root/".claude/skills").glob("*/SKILL.md"):
            text=file.read_text()
            self.assertEqual(re.search(r"^name: (.*)$",text,re.M).group(1),file.parent.name)
            for relative in re.findall(r"\]\((\.\./[^)]+)\)",text):
                self.assertTrue((file.parent/relative).resolve().is_file(),relative)

    def test_pending_approval_blocks_write(self):
        self.assertEqual(self.hook("PreToolUse",tool_name="Write",tool_input={"file_path":str(self.root/"main.py"),"content":"print(1)"}).returncode,2)

    def test_prewrite_blocks_inline(self):
        self.approve()
        r=self.hook("PreToolUse",tool_name="Write",tool_input={"file_path":str(self.root/"page.html"),"content":"<style>p{color:red}</style>"})
        self.assertEqual(r.returncode,2)

    def test_governance_protected_direct_edit(self):
        self.approve()
        r=self.hook("PreToolUse",tool_name="Edit",tool_input={"file_path":str(self.config/"policy.json")})
        self.assertEqual(r.returncode,2)

    def test_post_shell_and_stop_rework(self):
        self.approve()
        self.hook("SessionStart")
        f=self.root/"page.html"
        f.write_text('<button style="color:red">Save</button>')
        post=self.hook("PostToolUse",tool_name="Bash")
        self.assertIn("WEB-INLINE-STYLE",post.stdout)
        stop=self.hook("Stop")
        self.assertEqual(json.loads(stop.stdout)["decision"],"block")
        f.write_text('<button class="save">{{ save_label }}</button>')
        stop=self.hook("Stop")
        self.assertEqual(stop.returncode,0)
        state=json.loads(next((self.root/".hms-state").glob("*.json")).read_text())
        self.assertEqual(state["status"],"GATE_PASS")

    def test_bounded_rework_and_restoration(self):
        self.approve()
        self.hook("SessionStart")
        (self.root/"page.html").write_text('<button style="color:red">Save</button>')
        for _ in range(3):
            self.assertEqual(json.loads(self.hook("Stop").stdout)["decision"],"block")
        self.assertIn("BLOCKED",self.hook("Stop").stdout)
        self.assertIn("BLOCKED",self.hook("SessionStart").stdout)

    def test_edit_blocks_new_inline_and_allows_extraction(self):
        self.approve()
        f = self.root / "page.html"
        f.write_text('<button class="save">{{ save_label }}</button>')
        bad = self.hook("PreToolUse", tool_name="Edit", tool_input={
            "file_path": str(f), "old_string": 'class="save"', "new_string": 'style="color:red"'})
        self.assertEqual(bad.returncode, 2)
        good = self.hook("PreToolUse", tool_name="Edit", tool_input={
            "file_path": str(f), "old_string": 'class="save"', "new_string": 'class="primary"'})
        self.assertEqual(good.returncode, 0)
        self.assertIn('class="save"', f.read_text())

    def test_incomplete_approved_record_denies_source(self):
        (self.config / "decision.json").write_text(json.dumps({"status": "approved"}))
        result = self.hook("PreToolUse", tool_name="Write",
                           tool_input={"file_path": "app.py", "content": "x = 1"})
        self.assertEqual(result.returncode, 2)

    def test_report_hash_required_for_direct_source_write(self):
        self.approve()
        report = self.root / "fixture-report.md"
        self.hook("SessionStart")
        report.write_text(report.read_text() + " changed")
        result = self.hook("PreToolUse", tool_name="Write",
                           tool_input={"file_path":"app.py","content":"x = 1"})
        self.assertEqual(result.returncode, 2)
        self.assertIn("report", result.stderr)
        self.assertIn("BLOCKED", self.hook("Stop").stdout)
        draft = self.hook("PreToolUse", tool_name="Write",
                          tool_input={"file_path":".hms-state/audit/plan.json","content":"{}"})
        self.assertEqual(draft.returncode, 0)

    def test_restart_recovers_and_revalidates_previous_failure(self):
        self.approve()
        self.hook("SessionStart")
        f = self.root / "page.html"
        f.write_text('<button style="color:red">Save</button>')
        self.hook("PostToolUse", tool_name="Bash")
        self.hook("Stop")
        start = self.hook("SessionStart", session_id="new-context")
        self.assertIn("WEB-INLINE-STYLE", start.stdout)
        stop = self.hook("Stop", session_id="new-context")
        self.assertEqual(json.loads(stop.stdout)["decision"], "block")
        f.write_text('<button class="save">{{ save_label }}</button>')
        self.hook("Stop", session_id="new-context")
        states = [json.loads(p.read_text())["status"] for p in (self.root/".hms-state").glob("*.json")]
        self.assertCountEqual(states, ["GATE_PASS", "REVALIDATED"])

    def test_task_completion_never_accepts_exhausted_rework(self):
        self.approve()
        self.hook("SessionStart")
        (self.root / "page.html").write_text('<button style="color:red">Save</button>')
        for _ in range(5):
            self.assertEqual(self.hook("TaskCompleted").returncode, 2)

    def test_policy_change_invalidates_gate(self):
        self.approve()
        self.hook("SessionStart")
        (self.config/"decision.json").write_text(json.dumps({"status":"pending"}))
        self.assertIn("BLOCKED", self.hook("Stop").stdout)

    def test_install_preserves_existing_instructions(self):
        settings=self.root/".claude/settings.json"
        data=json.loads(settings.read_text())
        data["permissions"]={"allow":["Read"]}
        settings.write_text(json.dumps(data))
        command=[sys.executable,str(KIT/"install.py"),"--target",str(self.root),"--enable-hooks"]
        subprocess.run(command,check=True,capture_output=True)
        allow = json.loads(settings.read_text())["permissions"]["allow"]
        self.assertEqual("Read", allow[0])  # the project's own rule is kept, first and untouched
        self.assertTrue(all(r.startswith("Bash(python3 .claude/engineering/workflow.py ") for r in allow[1:]))  # only controller rules are added
        self.assertEqual((self.root/"CLAUDE.md").read_text().count("<!-- good-ai-coding-architecture -->"),1)

if __name__ == "__main__":
    unittest.main()
