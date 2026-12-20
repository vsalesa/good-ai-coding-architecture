"""Content-addressed store for the controller's control files.

A file is kept once under its SHA-256; restore points and slim working files name it by that hash instead of copying
it. Reading verifies the hash, so a reference is as strong as the copy it replaced: a missing or changed object is a
blocked state with a doctor exit, never a silent mismatch. Sealed approvals are unaffected: the sealed bundle is still
one complete file whose own hash the approval binds.
"""
import hashlib
import json
import os
from pathlib import Path
import tempfile

STORE = Path(".hms-state/objects")
LAYOUT = 2  # state["layout"]: tasks started by this controller use references; older tasks keep their full copies


class StoreError(ValueError):
    pass


def digest(data):
    return hashlib.sha256(data).hexdigest()


def _path(root, sha):
    if len(sha) != 64 or any(c not in "0123456789abcdef" for c in sha):
        raise StoreError(f"Stored object reference is not a SHA-256: {sha[:20]}")
    return root / STORE / sha[:2] / sha


def put(root, data):
    sha = digest(data)
    target = _path(root, sha)
    if target.is_file() and digest(target.read_bytes()) == sha:
        return sha
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=target.parent)
    with os.fdopen(fd, "wb") as handle:
        handle.write(data)
    os.replace(tmp, target)
    return sha


def get(root, sha):
    target = _path(root, sha)
    try:
        data = target.read_bytes()
    except OSError:
        raise StoreError(f"Stored object {sha[:12]} is missing; use back, amend or restart") from None
    if digest(data) != sha:
        raise StoreError(f"Stored object {sha[:12]} is damaged (its bytes no longer match its hash); use back, amend or restart")
    return data


def check(root, shas):
    """Names of the stored objects among shas that are missing or damaged."""
    bad = []
    for sha in sorted(set(shas)):
        try:
            get(root, sha)
        except StoreError as exc:
            bad.append(str(exc))
    return bad


def collect(root, keep):
    """Delete stored objects nobody refers to any more."""
    base = root / STORE
    if not base.is_dir():
        return 0
    removed = 0
    for path in base.rglob("*"):
        if path.is_file() and path.name not in keep:
            path.unlink()
            removed += 1
    return removed


def referenced(root):
    """Every sha named by a restore point of any task."""
    found = set()
    for meta in (root / ".hms-state/restore").glob("*/*/meta.json"):
        try:
            record = json.loads(meta.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if record.get("store"):
            found.update(record.get("files", {}).values())
    return found
