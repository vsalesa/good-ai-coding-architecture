"""Read-only local configuration inventory and stack-specific research seeds."""
from __future__ import annotations

import argparse
from fnmatch import fnmatch
import json
import os
import re
from pathlib import Path
import shutil
import sys

from quality import SKIP_DIRS


def collect(root):
    catalogue = json.loads(Path(__file__).with_name("toolbox.json").read_text(encoding="utf-8"))
    profiles = []
    markers = {p["name"]: [] for p in catalogue["profiles"]}
    local_skills = []
    manifest_names = {"pyproject.toml", "requirements.txt", "package.json", "Pipfile", "setup.py", "pom.xml", "build.gradle", "build.gradle.kts", "Cargo.toml"}
    for path in sorted(root.glob(".*")):
        folder = path / "skills"
        if path.is_symlink() or folder.is_symlink() or not folder.is_dir():
            continue
        for skill in sorted(folder.glob("*/SKILL.md")):
            if skill.is_file() and not skill.is_symlink() and skill.resolve().is_relative_to(root):
                local_skills.append(skill.relative_to(root).as_posix())
    for directory, dirs, names in os.walk(root, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("."))
        for name in sorted(names):
            path = Path(directory) / name
            if path.is_symlink() or not path.is_file():
                continue
            content = ""
            if (name in manifest_names or fnmatch(name, "requirements*.txt")) and path.stat().st_size <= 256 * 1024:
                try:
                    content = path.read_text(encoding="utf-8").lower()
                except (OSError, UnicodeError):
                    pass
            for profile in catalogue["profiles"]:
                for hint in profile.get("dependency_hints", []):
                    if re.search(r"(?<![\w-])" + re.escape(hint) + r"(?![\w-])", content):
                        markers[profile["name"]].append(f"{path.relative_to(root).as_posix()} (indicator: {hint})")
                if any(fnmatch(name, pattern) for pattern in profile["markers"]):
                    markers[profile["name"]].append(path.relative_to(root).as_posix())
    all_tools = set(catalogue["cross_stack"]["tools"])
    queries = list(catalogue["cross_stack"]["queries"])
    for profile in catalogue["profiles"]:
        evidence = markers[profile["name"]]
        if evidence:
            profiles.append({**profile, "evidence": evidence})
            queries.extend(profile["queries"])
            all_tools.update(profile["tools"])
    agent_tracks = []
    if any(p["name"] == "AI agents / RAG" for p in profiles):
        agent_tracks = json.loads(Path(__file__).with_name("agent-research-tracks.json").read_text(encoding="utf-8"))["tracks"]
    return {
        "agent_research_tracks": agent_tracks,
        "status": "LOCAL_INVENTORY_ONLY",
        "scope": "Filename and bounded dependency-manifest hints; no project execution or outside search. Confirm frameworks, versions, domains and host skills with actual evidence.",
        "profiles": profiles,
        "local_skill_paths": local_skills,
        "path_tools": {name: bool(shutil.which(name)) for name in sorted(all_tools)},
        "search_queries": queries,
        "cross_stack_patterns": catalogue["cross_stack"]["patterns"],
        "next": "Run skill-discovery using host search, verify candidates and recommend necessary installations; choose architecture and deterministic tools, then generate a human-reviewed plan report.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    root = args.root.resolve()
    if not root.is_dir():
        parser.error("Project root must be a directory")
    print(json.dumps(collect(root), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
