"""Launch the installed project-local GAICA profile in Claude Code."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from install import MARKER, CORE, hook_groups  # reuse the installer contract


BOOTSTRAP_CONTEXT = (
    "GAICA is already installed in the initial working directory, which is the project root "
    "for this session. Its folder name is irrelevant. Use this root even for a greenfield "
    "project containing only GAICA files; let the workflow inventory determine project mode. "
    "gaica-setup is an alternative installer skill, not a required runtime skill. "
    "Use the installed .claude/engineering/workflow.py and routed skills. "
    "Do not propose another root or reinstall unless the user requests it or a concrete "
    "installation deficiency is diagnosed. Keep all existing approval and policy gates."
)


def validate_project(root):
    required = (
        "CLAUDE.md", ".claude/settings.json",
        CORE / "hooks.py", CORE / "gcr.py", CORE / "routes.json",
        CORE / "workflow.py", CORE / "policy.json",
        ".claude/skills/good-ai-coding-architecture/SKILL.md",
    )
    missing = [str(p) for p in required if not (root / p).is_file()]
    if missing:
        raise ValueError("Missing GAICA Claude profile files: " + ", ".join(missing))
    if MARKER not in (root / "CLAUDE.md").read_text(encoding="utf-8"):
        raise ValueError("CLAUDE.md does not contain the GAICA installation marker.")
    settings = json.loads((root / ".claude/settings.json").read_text(encoding="utf-8"))
    local = root / ".claude/settings.local.json"
    override = json.loads(local.read_text(encoding="utf-8")) if local.exists() else {}
    if settings.get("disableAllHooks") or override.get("disableAllHooks"):
        raise ValueError("Project settings disable hooks. Review the settings before launching.")
    hooks = settings.get("hooks", {})
    missing = [event for event, group in hook_groups("claude").items()
               if group not in hooks.get(event, [])]
    if missing:
        raise ValueError("GAICA hook configuration missing: " + ", ".join(missing))
    if any(os.environ.get(key) not in (None, "", "0", "false")
           for key in ("CLAUDE_CODE_SIMPLE", "CLAUDE_CODE_SAFE_MODE")):
        raise ValueError("Claude bare/safe mode is enabled in the environment.")
    if not shutil.which("python3"):
        raise ValueError("The installed Claude hooks require python3 on PATH.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Validate without starting Claude")
    args = parser.parse_args(argv)
    try:
        validate_project(Path.cwd())
        executable = shutil.which("claude")
        if not executable:
            raise ValueError("Claude Code not found on PATH. Install it and sign in normally.")
    except (OSError, ValueError, TypeError, AttributeError) as exc:
        print(f"GAICA: {exc}", file=sys.stderr)
        print("From the project root, review: gaica install --target . --harness claude --enable-hooks --dry-run", file=sys.stderr)
        return 1
    print(f"GAICA: project root {Path.cwd()}. Profile installed; native hook configuration found. "
          "Claude trust and effective policy still apply.", flush=True)
    if args.check:
        return 0
    # Keep the existing environment, working directory, authentication and permissions.
    # No safe/bare mode, setting overrides, shell interpolation or automatic installation.
    command = [executable, "--append-system-prompt", BOOTSTRAP_CONTEXT]
    try:
        if os.name == "posix":
            os.execv(executable, command)
            return 0  # exec replaces this process; reachable only with a test double
        return subprocess.call(command)
    except OSError as exc:
        print(f"GAICA: Cannot launch Claude Code: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())


