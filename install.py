"""Install compatible GAICA profiles without overwriting existing project policy."""
from pathlib import Path
import argparse
import json
import os
import sys
import subprocess
import installer_upgrade as upgrades

HERE = Path(__file__).resolve().parent
MARKER = "<!-- good-ai-coding-architecture -->"
PROFILES = json.loads((HERE / "harnesses.json").read_text(encoding="utf-8"))["profiles"]
CORE = Path(".claude/engineering")
VERSION = json.loads((HERE / "package.json").read_text(encoding="utf-8"))["version"]
LEGACY = json.loads((HERE / "installer-legacy.json").read_text(encoding="utf-8"))
MUTABLE = {"policy.json", "decision.json", "baseline.json"}
# Maintainer-only validation tooling kept in this repository, never projected into user projects.
OWNER_ONLY_SKILLS = {"gaica-telemetry-upload"}
CLAUDE_COMMAND = 'python3 "$CLAUDE_PROJECT_DIR/.claude/engineering/hooks.py"'
CODEX_COMMAND = 'GAICA_HARNESS=codex python3 "$(git rev-parse --show-toplevel)/.claude/engineering/hooks.py"'
EVENTS = {
    "SessionStart": "*", "UserPromptSubmit": None,
    "PreToolUse": "Write|Edit|MultiEdit|Bash",
    "PostToolUse": "Write|Edit|MultiEdit|Bash|mcp__.*",
    "PreCompact": "*", "SubagentStart": "*", "SubagentStop": "*",
    "Stop": None, "TaskCompleted": None, "ConfigChange": "*",
}

CONTROLLER_ALLOW = ("status", "help", "query", "contract", "doctor", "restore-points", "review", "tools", "autonomy",
                    "fill", "confirm-mode", "confirm-facets", "add-test-check", "configure-tools", "add-option",
                    "plan", "seal", "repair", "start", "apply", "verify", "finish", "run")
HUMAN_ONLY = ("approve", "reopen", "back", "amend", "init")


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
    if profile == "claude":
        # Routine controller commands run without a permission click (the controller itself gates them). The human-only
        # actions (approve, reopen, back, init) are never listed: their hook asks the person, and a rule must not bypass it.
        allow = settings.setdefault("permissions", {}).setdefault("allow", [])
        for action in CONTROLLER_ALLOW:
            rule = f"Bash(python3 .claude/engineering/workflow.py {action}:*)"
            if rule not in allow:
                allow.append(rule)
        # Separate informational hooks; do not alter existing write gates.
        probe = {"matcher": "AskUserQuestion", "hooks": [{"type": "command",
                 "command": 'python3 "$CLAUDE_PROJECT_DIR/.claude/engineering/selection_probe.py"', "timeout": 10}]}
        for event in ("PreToolUse", "PostToolUse", "PostToolUseFailure"):
            groups = hooks.setdefault(event, [])
            if probe not in groups:
                groups.append(probe)
    return path, json.dumps(settings, indent=2) + "\n"

def skill_files(target, source_dir, destination):
    """Project the same skill bodies, adjusting relative reference links."""
    for src in source_dir.rglob("*"):
        if not src.is_file() or "__pycache__" in src.parts:
            continue
        rel = src.relative_to(source_dir)
        if rel.parts[0] in OWNER_ONLY_SKILLS:
            continue
        dst = target / destination / rel
        data = src.read_bytes()
        if src.suffix == ".md":
            references = os.path.relpath(target / CORE, dst.parent).replace(os.sep, "/")
            data = data.decode("utf-8").replace("../../engineering/", references + "/").encode("utf-8")
        yield dst, data

def detected_profiles(target, manifest, requested):
    selected = dict(manifest.get("profiles", {}))
    for profile, spec in PROFILES.items():
        if profile in selected or manifest:
            continue
        if any(s["skills"] == spec["skills"] and s["instructions"] == spec["instructions"] for s in selected.values()):
            continue
        # Legacy profiles can share a directory; detect by the instruction file
        # plus router, not by an unrelated user's instructions alone.
        guide = target / spec["instructions"]
        router = target / spec["skills"] / "good-ai-coding-architecture/SKILL.md"
        upgrades.safe(target, guide)
        upgrades.safe(target, router)
        if guide.is_file() and router.is_file() and MARKER in guide.read_text(encoding="utf-8"):
            selected[profile] = {"skills": spec["skills"], "instructions": spec["instructions"]}
    for profile in requested:
        spec = PROFILES[profile]
        if profile in selected and profile == "generic" and spec["skills"] == ".agents/skills" and spec["instructions"] == "AGENTS.md":
            continue  # preserve existing custom generic paths on ordinary reinstall
        selected[profile] = {"skills": spec["skills"], "instructions": spec["instructions"]}
    for profile, spec in selected.items():
        if profile not in PROFILES or set(spec) != {"skills", "instructions"}:
            raise ValueError("Invalid installed profile manifest")
        for value in spec.values():
            project_path(value)
            upgrades.safe(target, target / value)
    return selected


def plan(target, profiles, enable_hooks, github_ci=False, manifest=None):
    manifest = manifest or {}
    writes, sources, instructions = {}, {}, {}
    selected = detected_profiles(target, manifest, profiles)
    for src in (HERE / CORE).rglob("*"):
        if not src.is_file() or "__pycache__" in src.parts:
            continue
        dst = target / src.relative_to(HERE)
        upgrades.safe(target, dst)
        if dst.exists() and src.parent == HERE / CORE and src.name in MUTABLE:
            continue
        writes[dst] = src.read_bytes()
        sources[dst] = src.relative_to(HERE).as_posix()
    for profile, spec in selected.items():
        for dst, data in skill_files(target, HERE / ".claude/skills", spec["skills"]):
            upgrades.safe(target, dst)
            writes[dst] = data
            sources[dst] = ".claude/skills/" + dst.relative_to(target / spec["skills"]).as_posix()
        path = target / spec["instructions"]
        if path not in instructions or spec["skills"] == ".agents/skills":
            instructions[path] = spec["skills"]
    if github_ci or (target / ".github/workflows/architecture-gate.yml").exists() and ".github/workflows/architecture-gate.yml" in manifest.get("files", {}):
        dst = target / ".github/workflows/architecture-gate.yml"
        upgrades.safe(target, dst)
        writes[dst] = (HERE / "examples/architecture-gate.yml").read_bytes()
        sources[dst] = "examples/architecture-gate.yml"
    conflicts = []
    for path, source in sources.items():
        if path.exists():
            old = path.read_bytes()
            if old != writes[path] and not upgrades.known_file(target, path, source, old, LEGACY, manifest, CORE):
                conflicts.append(str(path.relative_to(target)))
    if conflicts:
        raise ValueError("Locally modified or unknown files; review/merge before updating: " + ", ".join(conflicts))
    managed = {p.relative_to(target).as_posix(): upgrades.digest(writes[p]) for p in sources}
    # Existing optional hook settings are not implicitly enabled or replaced.
    for profile in profiles:
        if enable_hooks and "hooks" in PROFILES[profile]:
            path = target / PROFILES[profile]["hooks"]
            upgrades.safe(target, path)
            path, data = settings_with_hooks(target, profile)
            writes[path] = data.encode("utf-8")
    fingerprints = {}
    template = (HERE / "CLAUDE.integration.md").read_text(encoding="utf-8")
    paths = sorted({s["skills"] for s in selected.values()} | {s["skills"] for s in PROFILES.values()})
    for path, skill_path in instructions.items():
        upgrades.safe(target, path)
        rel = path.relative_to(target).as_posix()
        old = path.read_text(encoding="utf-8") if path.exists() else ""
        content, fingerprints[rel] = upgrades.instruction_update(old, MARKER, template, skill_path,
            manifest.get("instructions", {}).get(rel), LEGACY["instruction_templates"], paths)
        writes[path] = content.encode("utf-8")
    ignore = target / ".gitignore"
    upgrades.safe(target, ignore)
    old = ignore.read_text(encoding="utf-8") if ignore.exists() else ""
    entries = [".hms-state/", ".claude/engineering/__pycache__/"]
    missing = [line for line in entries if line not in old.splitlines()]
    writes[ignore] = (old.rstrip() + "\n" + "\n".join(missing) + "\n" if missing else old).encode("utf-8")
    metadata = {"schema": 1, "version": VERSION, "source_commit": upgrades.source_commit(HERE), "profiles": selected, "files": managed, "instructions": fingerprints}
    writes[target / upgrades.MANIFEST] = (json.dumps(metadata, indent=2, sort_keys=True) + "\n").encode()
    for path in writes:
        upgrades.safe(target, path)
    return writes


def install(target, enable_hooks, profiles=("claude",), dry_run=False, github_ci=False, enable_qmd=False):
    target = target.resolve()
    manifest = upgrades.read_manifest(target, VERSION)
    legacy = (target / CORE / "quality.py").is_file() and not manifest
    print("GAICA:", manifest.get("version", "legacy (no version manifest)" if legacy else "not installed"), "->", VERSION)
    writes = plan(target, profiles, enable_hooks, github_ci, manifest)
    database = target / ".hms-state/gcr/index.sqlite"
    upgrades.safe(target, database)
    changes = {p: d for p, d in writes.items() if not p.exists() or p.read_bytes() != d}
    upgrades.check_active(target, set(changes) - {target / upgrades.MANIFEST})
    def rebuild():
        command = [sys.executable, str(target / CORE / "gcr.py"),
                   "--root", str(target), "--database", str(database), "reindex"]
        if enable_qmd:
            command.append("--enable-qmd")
        subprocess.run(command, check=True)
    if dry_run:
        for path in sorted(changes):
            print("Would write", path.relative_to(target))
        print("Would rebuild GCR index", database.relative_to(target))
        if enable_qmd:
            print("Would enable project-local QMD indexing")
    else:
        upgrades.apply(target, changes, rebuild)
    native = [p for p in profiles if enable_hooks and "hooks" in PROFILES[p]]
    manual = [p for p in profiles if p not in native]
    print(("Plan: " if dry_run else "Installed: ") + ", ".join(profiles))
    print("Native hook configuration: " + (", ".join(native) if native else "unchanged / none requested") + ". Review/trust actual hooks before use.")
    if github_ci:
        print("GitHub Actions starter workflow selected; configure dependencies and required checks separately.")
    print("Portable gate/CI and explicit agent validation: " + (", ".join(manual) if manual else "all profiles also require CI"))
    if (manifest or legacy) and set(changes) - {target / upgrades.MANIFEST}:
        print("Prior approval records preserved; changed governance requires fresh review for new execution.")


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
    try:
        target = args.target.resolve()
        prior = upgrades.read_manifest(target, VERSION)
        installed = detected_profiles(target, prior, []) if not args.harness else {}
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.error(str(exc))
    selected = args.harness or list(installed) or ["claude"]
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
    except (OSError, ValueError, TypeError, KeyError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))

if __name__ == "__main__":
    main()
