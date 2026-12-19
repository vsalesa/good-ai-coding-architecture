"""Generate verifiable local citations or structured greenfield design arguments."""
from __future__ import annotations

import hashlib
from pathlib import Path
import re

from workflow_scope import valid_scope

# Installer-created bookkeeping alone is not an existing software project.
BOOTSTRAP = {".gitignore", ".gitattributes", ".gitkeep"}
BRIEF_ONLY = BOOTSTRAP | {"readme.md", "license", "license.md", "notice", "brief.md",
                         "requirements.md", "spec.md", "docs/brief.md", "docs/requirements.md", "docs/spec.md"}
# Output of code-graph/indexing tools, regenerated from the project: proven
# derived artifacts that do not by themselves indicate an existing project.
DERIVED_DIRECTORIES = {"graphify-out"}
ARGUMENT_FIELDS = ("premise", "analysis", "tradeoff", "conclusion")
SHORT_ARGUMENT = {"REJECT", "NOT_APPLICABLE"}  # basis alone is enough; the row reason carries the motive
BASIS = {"OBSERVED_PROJECT", "REQUIREMENT", "DESIGN_ASSUMPTION", "CONSTRAINT"}
PLACEHOLDERS = {"todo", "tbd", "n/a", "na", "none", "-", "not applicable", "unknown", "placeholder"}
HEX = re.compile(r"[0-9a-f]{64}")
MAX_TEXT_BYTES = 4 * 1024 * 1024
MAX_SPAN_LINES = 100


def is_derived(name):
    """True below a known tool-output directory at any depth, case-insensitively (directories only)."""
    return any(part.lower() in DERIVED_DIRECTORIES for part in str(name).split("/")[:-1])


def classifying(initial):
    """Files that indicate existing software; the integrity inventory keeps all files."""
    return [p for p in initial if p.lower() not in BRIEF_ONLY and not is_derived(p)]


def project_mode(initial, requested="auto"):
    substantive = [p for p in initial if p.lower() not in BOOTSTRAP]
    if requested == "auto":
        return "rework" if classifying(initial) else "greenfield"
    if requested == "greenfield" and classifying(initial):
        left = ", ".join(classifying(initial)[:8])
        raise ValueError(f"Existing inventoried project artifacts require rework mode; cannot bypass file evidence. "
                         f"Files found: {left}. Either they are part of the project: run init with --mode rework; "
                         "or they are left over from an aborted run: move them out of the project (for example into /tmp) "
                         "and run init again")
    if requested == "rework" and not substantive:
        raise ValueError("Rework requires existing project evidence; no substantive baseline files")
    if requested not in {"greenfield", "rework"}:
        raise ValueError("Unknown evidence mode")
    return requested


def text(value, label):
    if not isinstance(value, str) or not value.strip() or value.strip().casefold() in PLACEHOLDERS:
        raise ValueError(f"Missing substantive {label}")
    return value.strip()


def argument(value, mode, short_ok=False):
    if not isinstance(value, dict):
        raise ValueError("Each candidate requires a structured argument")
    basis = value.get("basis")
    if basis not in BASIS or (mode == "greenfield" and basis == "OBSERVED_PROJECT"):
        raise ValueError("Invalid argument basis for project mode; identify requirements, constraints or assumptions")
    if short_ok and all(value.get(key) in (None, "") for key in ARGUMENT_FIELDS):
        return {"basis": basis}
    fields = {key: text(value.get(key), f"argument.{key}") for key in ARGUMENT_FIELDS}
    if len({" ".join(v.casefold().split()) for v in fields.values()}) != len(fields):
        raise ValueError("Argument sections must be distinct, not repeated filler")
    return {"basis": basis, **fields}


def initial_hash(initial, name):
    if (not isinstance(name, str) or name.endswith("/") or not valid_scope(name)
            or name.lower() in BOOTSTRAP or name not in initial):
        raise ValueError(f"Evidence path is not a substantive initial project file: {name}")
    if is_derived(name):
        raise ValueError(f"Evidence path is derived tool output, not project evidence; cite the source file: {name}")
    fingerprint = initial[name]
    if not isinstance(fingerprint, str) or not re.fullmatch(r"[0-9]+:[0-9a-f]{64}", fingerprint):
        raise ValueError(f"Evidence must be a regular inventoried file, not a symlink: {name}")
    return fingerprint.split(":", 1)[1]


def file_capture(root, name, expected):
    path = root / name
    if (not path.is_file() or not path.resolve().is_relative_to(root)
            or any(p.is_symlink() for p in (path, *path.parents) if p != root and p.is_relative_to(root))):
        raise ValueError(f"Evidence file missing, symlinked or outside project: {name}")
    h = hashlib.sha256()
    data = bytearray()
    size = 0
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
            size += len(chunk)
            if size <= MAX_TEXT_BYTES:
                data.extend(chunk)
    if h.hexdigest() != expected:
        raise ValueError(f"Evidence file changed since initialization: {name}")
    if size > MAX_TEXT_BYTES:
        return size, None, "OVERSIZE"
    if not data:
        return size, None, "EMPTY"
    try:
        data.decode("utf-8")
    except UnicodeError:
        return size, None, "NON_UTF8"
    if b"\0" in data:
        return size, None, "BINARY"
    return size, bytes(data).splitlines(keepends=True), None


def span_bounds(anchor):
    first, last = anchor.get("start_line"), anchor.get("end_line")
    if (type(first) is not int or type(last) is not int or not 1 <= first <= last
            or last - first + 1 > MAX_SPAN_LINES):
        raise ValueError(f"Evidence needs a valid 1-based inclusive span of at most {MAX_SPAN_LINES} lines")
    return first, last


def anchor_receipt(anchor, initial, root=None, cache=None):
    if not isinstance(anchor, dict):
        raise ValueError("Evidence anchor must be an object")
    name = anchor.get("path")
    expected = initial_hash(initial, name)
    kind = anchor.get("kind")
    if kind not in {"lines", "file"}:
        raise ValueError("Evidence kind must be lines or file")
    result = {"path": name, "kind": kind, "observation": text(anchor.get("observation"), "file observation")}
    if kind == "lines":
        first, last = span_bounds(anchor)
        result.update(start_line=first, end_line=last)
    if root is not None:
        # Never trust a harness-supplied receipt. Capture from the initial bytes.
        cache = {} if cache is None else cache
        if name not in cache:
            if len(cache) >= 16:
                cache.pop(next(iter(cache)))
            cache[name] = file_capture(root, name, expected)
        size, lines, limitation = cache[name]
        receipt = {"file_sha256": expected, "size_bytes": size}
        if kind == "lines":
            if lines is None or last > len(lines):
                raise ValueError(f"Evidence line span unavailable/out of range: {name}")
            receipt.update(line_count=len(lines), span_sha256=hashlib.sha256(b"".join(lines[first-1:last])).hexdigest())
        else:
            if lines is not None:
                raise ValueError(f"Text file evidence requires exact line references: {name}")
            receipt["limitation"] = limitation
    else:
        # Sealed evidence is historical. Implementation may have changed the files.
        receipt = anchor.get("receipt")
        if (not isinstance(receipt, dict) or receipt.get("file_sha256") != expected
                or type(receipt.get("size_bytes")) is not int or receipt["size_bytes"] < 0):
            raise ValueError(f"Missing or invalid baseline evidence receipt: {name}")
        if kind == "lines":
            if (type(receipt.get("line_count")) is not int or receipt["line_count"] < last
                    or not isinstance(receipt.get("span_sha256"), str) or not HEX.fullmatch(receipt["span_sha256"])):
                raise ValueError(f"Invalid sealed line evidence receipt: {name}")
        elif receipt.get("limitation") not in {"EMPTY", "OVERSIZE", "NON_UTF8", "BINARY"}:
            raise ValueError(f"Whole-file evidence must state its limitation: {name}")
    return {**result, "receipt": receipt}


def anchor_required(row, mode):
    """Rework rows cite project files, except N/A rows whose stated basis is not the project (owner decision 2026-12-18)."""
    if mode != "rework":
        return False
    if not isinstance(row, dict):
        return True
    basis = row["argument"].get("basis") if isinstance(row.get("argument"), dict) else None
    return not (row.get("decision") == "NOT_APPLICABLE" and isinstance(basis, str)
                and basis in BASIS - {"OBSERVED_PROJECT"})


def evaluate(row, mode, initial, root=None, cache=None):
    if mode not in {"greenfield", "rework"}:
        raise ValueError("Evidence mode missing; restart with the current workflow")
    value = argument(row.get("argument"), mode, short_ok=row.get("decision") in SHORT_ARGUMENT)
    anchors = row.get("evidence")
    if not isinstance(anchors, list):
        raise ValueError("Evidence must be an array (empty only for greenfield)")
    if anchor_required(row, mode) and not anchors:
        raise ValueError("Every rework candidate needs evidence anchored to an initial project file")
    captured = [anchor_receipt(a, initial, root, cache) for a in anchors]
    identities = [(a["path"], a.get("start_line"), a.get("end_line")) for a in captured]
    if len(identities) != len(set(identities)):
        raise ValueError("Duplicate evidence anchor")
    return value, captured


def report_rows(evaluations):
    for row in evaluations:
        for anchor in row["evidence"]:
            receipt = anchor["receipt"]
            location = (f'{anchor["path"]}:{anchor["start_line"]}-{anchor["end_line"]}'
                        if anchor["kind"] == "lines" else anchor["path"])
            yield [row["candidate"], location, anchor["observation"], receipt["file_sha256"],
                   receipt.get("span_sha256", receipt.get("limitation", ""))]
