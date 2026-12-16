"""Content inventory and explicit path boundaries for workflow slices."""
from __future__ import annotations

import fnmatch
import hashlib
import os
from pathlib import Path, PurePosixPath
import subprocess

from quality import CONFIG, SKIP_DIRS

GOVERNANCE = ("CLAUDE.md", "AGENTS.md", "GEMINI.md", ".github/copilot-instructions.md",
              ".github/workflows/", ".claude/", ".agents/", ".codex/", ".cursor/", ".opencode/", ".gemini/")
DRAFTS = {".hms-state/workflow/evaluation.json", ".hms-state/audit/plan.json"}


def protected(path):
    return any(path.startswith(item) if item.endswith("/") else path == item for item in GOVERNANCE)


def valid_scope(path):
    if not isinstance(path, str) or not path or "\\" in path or any(c in path for c in "*?[]"):
        return False
    parsed = PurePosixPath(path)
    return (not parsed.is_absolute() and ".." not in parsed.parts and parsed.as_posix() != "."
            and parsed.as_posix() == path.rstrip("/") and not protected(path)
            and parsed.parts[0] not in SKIP_DIRS)


def covers(path, scopes):
    return any(path.startswith(item) if item.endswith("/") else path == item for item in scopes)


def inventory(root, policy):
    """Hash tracked/unignored files, not only supported source extensions."""
    try:
        raw = subprocess.check_output(["git", "-C", str(root), "ls-files", "-z", "--cached",
                                       "--others", "--exclude-standard"], stderr=subprocess.DEVNULL)
        paths = {root / os.fsdecode(name) for name in raw.split(b"\0") if name}
    except (OSError, subprocess.CalledProcessError):
        paths = set()
        for directory, dirs, names in os.walk(root, followlinks=False):
            paths.update(Path(directory) / name for name in names)
            paths.update(Path(directory) / name for name in dirs if (Path(directory) / name).is_symlink())
            dirs[:] = [name for name in dirs if name not in SKIP_DIRS]
    result = {}
    for path in sorted(paths):
        relative = path.relative_to(root)
        name = relative.as_posix()
        # The controller owns its artifacts; governance is fingerprinted separately.
        if protected(name) or any(part in SKIP_DIRS for part in relative.parts):
            continue
        if any(fnmatch.fnmatch(name, pattern) for pattern in policy.get("exclude", [])):
            continue
        if path.is_symlink():
            result[name] = "link:" + os.readlink(path)
        elif path.is_file() and path.resolve().is_relative_to(root):
            h = hashlib.sha256()
            with path.open("rb") as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    h.update(chunk)
            result[name] = f"{path.stat().st_mode & 0o111}:{h.hexdigest()}"
    return result


def changes(before, after):
    return sorted(path for path in before.keys() | after.keys() if before.get(path) != after.get(path))
