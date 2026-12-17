"""Install compatible GAICA profiles without overwriting existing project policy."""
from pathlib import Path
import argparse
import json
import os
import sys
import subprocess

HERE = Path(__file__).resolve().parent
MARKER = "<!-- good-ai-coding-architecture -->"
PROFILES = json.loads((HERE / "harnesses.json").read_text(encoding="utf-8"))["profiles"]
CORE = Path(".claude/engineering")
MUTABLE = {"policy.json", "decision.json", "baseline.json"}
CLAUDE_COMMAND = 'python3 "$CLAUDE_PROJECT_DIR/.claude/engineering/hooks.py"'
CODEX_COMMAND = 'GAICA_HARNESS=codex python3 "$(git rev-parse --show-toplevel)/.claude/engineering/hooks.py"'
EVENTS = {
    "SessionStart": "*", "UserPromptSubmit": None,
    "PreToolUse": "Write|Edit|MultiEdit|Bash",
    "PostToolUse": "Write|Edit|MultiEdit|Bash|mcp__.*",
    "PreCompact": "*", "SubagentStart": "*", "SubagentStop": "*",
    "Stop": None, "TaskCompleted": None, "ConfigChange": "*",
}

def hook_groups(profile):
    events = EVENTS.copy()
    command = CLAUDE_COMMAND
    if profile == "codex":
        command = CODEX_COMMAND
        for event in ("TaskCompleted", "ConfigChange"):
            events.pop(event)
        for event in ("PreToolUse", "PostToolUse"):
            events[event] += "|apply_patch"
    result = {}
    for event, matcher in events.items():
        entry = {"hooks": [{"type": "command", "command": command,
                           "timeout": 180 if event in {"Stop", "SubagentStop", "TaskCompleted"} else 30}]}
        if matcher is not None:
            entry["matcher"] = matcher
        result[event] = entry
    return result

def settings_with_hooks(target, profile="claude"):
    path = target / PROFILES[profile]["hooks"]
    settings = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    hooks = settings.setdefault("hooks", {})
    for event, entry in hook_groups(profile).items():
        groups = hooks.setdefault(event, [])
        if entry not in groups:
            groups.append(entry)
    return path, json.dumps(settings, indent=2) + "\n"

def skill_files(target, source_dir, destination):
    """Project the same skill bodies, adjusting relative reference links."""
    for src in source_dir.rglob("*"):
        if not src.is_file() or "__pycache__" in src.parts:
            continue
        rel = src.relative_to(source_dir)
        dst = target / destination / rel
        data = src.read_bytes()
        if src.suffix == ".md":
            references = os.path.relpath(target / CORE, dst.parent).replace(os.sep, "/")
            data = data.decode("utf-8").replace("../../engineering/", references + "/").encode("utf-8")
        yield dst, data

def append_instructions(path, skill_path):
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    if MARKER in old:
        # Keep existing valid instructions when multiple profiles share AGENTS.md.
        return old
    template = (HERE / "CLAUDE.integration.md").read_text(encoding="utf-8")
    template = template.replace(".claude/skills/", skill_path + "/")
    return old.rstrip() + "\n\n" + MARKER + "\n" + template + "\n"

def plan(target, profiles, enable_hooks, github_ci=False):
    writes = {}
    for src in (HERE / CORE).rglob("*"):
        if not src.is_file() or "__pycache__" in src.parts:
            continue
        dst = target / src.relative_to(HERE)
        if dst.exists() and src.parent == HERE / CORE and src.name in MUTABLE:
            continue  # preserve human approval, policy and baseline across installations
        writes[dst] = src.read_bytes()
    for profile in profiles:
        spec = PROFILES[profile]
        writes.update(skill_files(target, HERE / ".claude/skills", spec["skills"]))
    if github_ci:
        writes[target / ".github/workflows/architecture-gate.yml"] = (HERE / "examples/architecture-gate.yml").read_bytes()
    conflicts = [str(path) for path, data in writes.items() if path.exists() and path.read_bytes() != data]
    if conflicts:
        raise ValueError("Conflicting files; review/merge manually before installing: " + ", ".join(conflicts))
    # Refuse to write through symlinks, including symlinked parent directories.
    instructions = {}
    for profile in profiles:
        spec = PROFILES[profile]
        path = target / spec["instructions"]
        # For shared instruction files, prefer the interoperable skills directory.
        if path not in instructions or spec["skills"] == ".agents/skills":
            instructions[path] = spec["skills"]
        if enable_hooks and "hooks" in spec:
            path, data = settings_with_hooks(target, profile)
            writes[path] = data.encode("utf-8")
    for path, skill_path in instructions.items():
        writes[path] = append_instructions(path, skill_path).encode("utf-8")
    ignore = target / ".gitignore"
    old = ignore.read_text(encoding="utf-8") if ignore.exists() else ""
    entries = [".hms-state/", ".claude/engineering/__pycache__/"]
    missing = [line for line in entries if line not in old.splitlines()]
    writes[ignore] = (old.rstrip() + "\n" + "\n".join(missing) + "\n" if missing else old).encode("utf-8")
    for path in writes:
        if not path.resolve().is_relative_to(target) or any(p.is_symlink() for p in (path, *path.parents) if p != target and p.is_relative_to(target)):
            raise ValueError("Refusing symlinked installation path: " + str(path))
    return writes

def install(target, enable_hooks, profiles=("claude",), dry_run=False, github_ci=False, enable_qmd=False):
    target = target.resolve()
    writes = plan(target, profiles, enable_hooks, github_ci)
    database = target / ".hms-state/gcr/index.sqlite"
    if any(p.is_symlink() for p in (database, database.parent, database.parent.parent)):
        raise ValueError("Refusing symlinked GCR database path")
    for path, data in sorted(writes.items()):
        if path.exists() and path.read_bytes() == data:
            continue
        if dry_run:
            print("Would write", path.relative_to(target))
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    if dry_run:
        print("Would rebuild GCR index", database.relative_to(target))
        if enable_qmd:
            print("Would enable project-local QMD indexing")
    else:
        command = [sys.executable, str(target / CORE / "gcr.py"),
                   "--root", str(target), "--database", str(database), "reindex"]
        if enable_qmd:
            command.append("--enable-qmd")
        subprocess.run(command, check=True)
    native = [p for p in profiles if enable_hooks and "hooks" in PROFILES[p]]
    manual = [p for p in profiles if p not in native]
    print(("Plan: " if dry_run else "Installed: ") + ", ".join(profiles))
    print("Native hook configuration: " + (", ".join(native) if native else "none") + ". Review/trust actual hooks before use.")
    if github_ci:
        print("GitHub Actions starter workflow selected; configure dependencies and required checks separately.")
    print("Portable gate/CI and explicit agent validation: " + (", ".join(manual) if manual else "all profiles also require CI"))

def project_path(raw):
    path = Path(raw)
    if path.is_absolute() or ".." in path.parts or not path.parts:
        raise argparse.ArgumentTypeError("Use a nonempty repository-relative path without '..'")
    return path.as_posix()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", required=True, type=Path)
    parser.add_argument("--harness", action="append", choices=[*PROFILES, "all"],
                        help="Repeat to install multiple harnesses; default: claude")
    parser.add_argument("--enable-hooks", action="store_true", help="Opt into supported native hooks (Claude and Codex)")
    parser.add_argument("--github-ci", action="store_true", help="Opt into the starter GitHub Actions architecture gate workflow")
    parser.add_argument("--skills-path", type=project_path, help="Override the generic harness skill directory")
    parser.add_argument("--instructions-path", type=project_path, help="Override the generic harness instruction file")
    parser.add_argument("--enable-qmd", action="store_true", help="Opt into project-local QMD indexing; requires QMD and may download models")
    parser.add_argument("--dry-run", action="store_true", help="Print changes without writing files")
    args = parser.parse_args()
    selected = args.harness or ["claude"]
    profiles = list(PROFILES) if "all" in selected else list(dict.fromkeys(selected))
    if args.skills_path or args.instructions_path:
        if profiles != ["generic"]:
            parser.error("Custom paths require --harness generic only")
        if args.skills_path:
            PROFILES["generic"]["skills"] = args.skills_path
        if args.instructions_path:
            PROFILES["generic"]["instructions"] = args.instructions_path
    try:
        install(args.target, args.enable_hooks, profiles, args.dry_run, args.github_ci, args.enable_qmd)
    except (OSError, ValueError, TypeError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))

if __name__ == "__main__":
    main()
