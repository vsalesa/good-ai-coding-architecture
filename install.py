"""Install the kit without overwriting conflicting files. Python 3.10+."""
from pathlib import Path
import argparse
import json
import shutil
import sys

HERE = Path(__file__).resolve().parent
MARKER = "<!-- good-ai-coding-architecture -->"
COMMAND = 'python3 "$CLAUDE_PROJECT_DIR/.claude/engineering/hooks.py"'
EVENTS = {
    "SessionStart": "*", "UserPromptSubmit": None,
    "PreToolUse": "Write|Edit|MultiEdit|Bash",
    "PostToolUse": "Write|Edit|MultiEdit|Bash|mcp__.*",
    "PreCompact": "*", "SubagentStart": "*", "SubagentStop": "*",
    "Stop": None, "TaskCompleted": None, "ConfigChange": "*",
}

def settings_with_hooks(target):
    path = target / ".claude/settings.json"
    settings = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    hooks = settings.setdefault("hooks",{})
    for event, matcher in EVENTS.items():
        entry={"hooks":[{"type":"command","command":COMMAND,"timeout":180 if event in {"Stop","SubagentStop","TaskCompleted"} else 30}]}
        if matcher is not None:
            entry["matcher"] = matcher
        groups = hooks.setdefault(event,[])
        if entry not in groups:
            groups.append(entry)
    return path,settings

def install(target, enable_hooks):
    target = target.resolve()
    sources = [p for p in (HERE/".claude").rglob("*") if p.is_file() and "__pycache__" not in p.parts]
    conflicts = []
    for src in sources:
        dst = target / src.relative_to(HERE)
        if dst.exists() and dst.read_bytes() != src.read_bytes():
            conflicts.append(str(dst))
    if conflicts:
        raise ValueError("Conflicting files; review/merge manually before installing: "+", ".join(conflicts))
    config = settings_with_hooks(target) if enable_hooks else None
    for src in sources:
        dst = target / src.relative_to(HERE)
        dst.parent.mkdir(parents=True,exist_ok=True)
        if not dst.exists():
            shutil.copyfile(src,dst)
    instruction = target / "CLAUDE.md"
    old = instruction.read_text(encoding="utf-8") if instruction.exists() else ""
    if MARKER not in old:
        instruction.write_text(old.rstrip()+"\n\n"+MARKER+"\n"+(HERE/"CLAUDE.integration.md").read_text(encoding="utf-8")+"\n",encoding="utf-8")
    ignore = target / ".gitignore"
    old = ignore.read_text(encoding="utf-8") if ignore.exists() else ""
    if ".hms-state/" not in old.splitlines():
        ignore.write_text(old.rstrip()+"\n.hms-state/\n.claude/engineering/__pycache__/\n",encoding="utf-8")
    if config:
        path,settings = config
        path.write_text(json.dumps(settings,indent=2)+"\n",encoding="utf-8")
    print("Installed skills and starter gate. Hooks " + ("enabled; verify with /hooks." if config else "not enabled; inspect and use --enable-hooks when ready."))

if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target",required=True,type=Path)
    parser.add_argument("--enable-hooks",action="store_true",help="Opt into Claude Code command hooks after reviewing them")
    args=parser.parse_args()
    try:
        install(args.target,args.enable_hooks)
    except (OSError,ValueError) as exc:
        sys.exit(str(exc))
