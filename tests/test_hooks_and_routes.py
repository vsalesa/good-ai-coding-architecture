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

    def hook(self,event, **kwargs):
        data={"hook_event_name":event,"session_id":"fixture","cwd":str(self.root)}
        data.update(kwargs)
        return subprocess.run([sys.executable,str(self.config/"hooks.py")],input=json.dumps(data),capture_output=True,text=True,env={**os.environ,"CLAUDE_PROJECT_DIR":str(self.root)})

    def approve(self):
        (self.config/"decision.json").write_text(json.dumps({"status":"approved","architecture":"modular","scaffold":"retain","approved_by":"fixture"}))

    def test_routes_resolve(self):
        registry=json.loads((self.config/"routes.json").read_text())
        names={p.parent.name for p in (self.root/".claude/skills").glob("*/SKILL.md")}
        routed=set(registry["always_for_code"])|set(registry["triggers"])
        for flow in registry["flows"].values():
            routed.update(flow)
        self.assertEqual(names,routed)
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

    def test_install_preserves_existing_instructions(self):
        settings=self.root/".claude/settings.json"
        data=json.loads(settings.read_text())
        data["permissions"]={"allow":["Read"]}
        settings.write_text(json.dumps(data))
        command=[sys.executable,str(KIT/"install.py"),"--target",str(self.root),"--enable-hooks"]
        subprocess.run(command,check=True,capture_output=True)
        self.assertEqual(json.loads(settings.read_text())["permissions"],{"allow":["Read"]})
        self.assertEqual((self.root/"CLAUDE.md").read_text().count("<!-- good-ai-coding-architecture -->"),1)

if __name__ == "__main__":
    unittest.main()
