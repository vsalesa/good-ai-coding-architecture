"""Approved, reusable provisioning recipes. No generated shell scripts or global installs."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tempfile

from verification_quality import parse_cases, parse_stdout, validate_test_counts
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request

KINDS = {"pip-install", "npm-install", "https-download"}
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}\Z")
PY_PACKAGE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*\Z")
NPM_PACKAGE = re.compile(r"(?:@[a-z0-9][a-z0-9_.-]*/)?[a-z0-9][a-z0-9_.-]*\Z")
PY_VERSION = re.compile(r"[0-9][A-Za-z0-9._+!-]*\Z")
NPM_VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+(?:[-+][A-Za-z0-9.\-+]+)?\Z")
HASH = re.compile(r"[0-9a-f]{64}\Z")
TOOL_ROOT = Path(".hms-state/tools")
DEFAULT_LIMIT = 128 * 1024 * 1024


def https_url(value):
    if not isinstance(value, str):
        raise ValueError("Provisioning requires an explicit HTTPS source")
    parsed = urlsplit(value)
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password
            or parsed.query or parsed.fragment or any(c.isspace() for c in value)):
        raise ValueError("Provisioning source must be HTTPS without credentials/query/fragment")
    return value


def validate(row):
    identity = row["id"]
    kind = row.get("kind", "command")
    if kind == "command":
        if type(row.get("capture_metrics", False)) is not bool:
            raise ValueError("capture_metrics must be a boolean")
        if type(row.get("require_test_counts", False)) is not bool:
            raise ValueError("require_test_counts must be a boolean")
        if row.get("require_test_counts") and not row.get("capture_metrics"):
            raise ValueError("Required test counts need capture_metrics")
        argv = row.get("argv")
        if not isinstance(argv, list) or not argv or not all(isinstance(a, str) and a for a in argv):
            raise ValueError(f"Invalid command argv: {identity}")
        return
    if "require_test_counts" in row or "capture_metrics" in row:
        raise ValueError("Test evidence flags are only valid for command operations")
    if kind not in KINDS or not isinstance(identity, str) or not ID.fullmatch(identity):
        raise ValueError(f"Unknown provisioning kind or invalid ID: {identity}")
    if "argv" in row:
        raise ValueError("Provisioning recipes generate argv; do not supply custom argv")
    timeout = row.get("timeout", 120)
    if type(timeout) is not int or not 1 <= timeout <= 3600:
        raise ValueError("Provisioning timeout must be 1–3600 seconds")
    if kind in {"pip-install", "npm-install"}:
        package, version = row.get("package"), row.get("version")
        package_re, version_re = (PY_PACKAGE, PY_VERSION) if kind == "pip-install" else (NPM_PACKAGE, NPM_VERSION)
        if (not isinstance(package, str) or not package_re.fullmatch(package)
                or not isinstance(version, str) or not version_re.fullmatch(version)):
            raise ValueError(f"Package and exact version are required: {identity}")
        https_url(row.get("index_url" if kind == "pip-install" else "registry"))
    else:
        https_url(row.get("url"))
        filename = row.get("filename")
        digest = row.get("sha256")
        if (not isinstance(filename, str) or not ID.fullmatch(filename) or filename in {".", ".."}
                or not isinstance(digest, str) or not HASH.fullmatch(digest)):
            raise ValueError("Download requires safe filename and expected lowercase SHA-256")
        maximum = row.get("max_bytes", DEFAULT_LIMIT)
        if type(maximum) is not int or not 1 <= maximum <= 1024 * 1024 * 1024:
            raise ValueError("Download size ceiling must be 1 byte–1 GiB")
        if type(row.get("executable", False)) is not bool:
            raise ValueError("executable must be a boolean")


def destination(row):
    validate(row)
    if row.get("kind", "command") == "command":
        raise ValueError("Raw command has no managed tool directory")
    # Same reviewed recipe = same tool directory; a version/source change gets a new directory.
    key = hashlib.sha256(json.dumps(row, sort_keys=True, separators=(",", ":")).encode()).hexdigest()[:12]
    return TOOL_ROOT / f"{row['id']}-{key}"


def preview(row):
    validate(row)
    kind = row.get("kind", "command")
    if kind == "command":
        return {"kind": "command", "argv": row["argv"], "timeout": row.get("timeout", 120),
                "capture_metrics": row.get("capture_metrics", False),
                **({"require_test_counts": True} if row.get("require_test_counts") else {})}
    output = destination(row).as_posix()
    return {**row, "destination": output, "path_reference": f"@gaica-tool:{row['id']}",
            **({"python_reference": f"@gaica-python:{row['id']}"} if kind == "pip-install" else {}),
            "execution": {
                "pip-install": "Create local venv, pip --isolated install --only-binary=:all: --no-input exact package version",
                "npm-install": "npm install --prefix destination --ignore-scripts --no-audit --no-fund --save-exact",
                "https-download": "HTTPS stream with size ceiling, verify SHA-256, atomic local placement; no execution",
            }[kind]}


def safe_directory(root, relative):
    path = root / relative
    if any(p.is_symlink() for p in (path, *path.parents) if p != root and p.is_relative_to(root)):
        raise ValueError("Provisioning destination must not use symlinks")
    path.mkdir(parents=True, exist_ok=True)
    if not path.resolve().is_relative_to(root):
        raise ValueError("Provisioning destination escapes project")
    return path


def reference(value, recipes):
    """Only explicit tool references are substituted; never evaluate shell or templates."""
    if value.startswith("@gaica-python:"):
        identity = value.split(":", 1)[1]
        if identity not in recipes or recipes[identity].get("kind") != "pip-install":
            raise ValueError(f"Unknown managed Python tool: {identity}")
        return identity, PurePosixPath("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if value.startswith("@gaica-tool:"):
        identity, _, suffix = value.split(":", 1)[1].partition("/")
        if identity not in recipes or recipes[identity].get("kind") not in KINDS:
            raise ValueError(f"Unknown managed tool: {identity}")
        relative = PurePosixPath(suffix)
        if relative.is_absolute() or ".." in relative.parts or chr(92) in suffix or ":" in suffix:
            raise ValueError("Managed tool reference cannot escape its destination")
        return identity, relative
    return None


def references(argv, recipes):
    return {parsed[0] for value in argv if (parsed := reference(value, recipes)) is not None}


def resolve_argv(root, argv, recipes):
    result = []
    for value in argv:
        parsed = reference(value, recipes)
        if parsed is None:
            result.append(value)
        else:
            identity, relative = parsed
            result.append(str(root / destination(recipes[identity]) / relative))
    return result


def argv_result(root, argv, timeout, capture_metrics=False, capture_cases=False):
    result = subprocess.run(argv, cwd=root, shell=False, capture_output=True,
                            text=True, timeout=timeout, errors="replace")
    receipt = {"exit_code": result.returncode, "output": (result.stdout + result.stderr)[-3000:]}
    if capture_metrics and result.returncode == 0:
        receipt["metrics"] = parse_stdout(result.stdout)
    if capture_cases and result.returncode == 0:
        receipt["cases"] = parse_cases(result.stdout)
    return receipt


class HTTPSRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        https_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def digest_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download(root, row):
    directory = safe_directory(root, destination(row))
    target = directory / row["filename"]
    if target.is_symlink() or (target.exists() and not target.is_file()):
        raise ValueError("Download target is not a regular file")
    expected = row["sha256"]
    maximum = row.get("max_bytes", DEFAULT_LIMIT)
    cached = target.is_file() and target.stat().st_size <= maximum and digest_file(target) == expected
    if not cached:
        opener = build_opener(HTTPSRedirect())
        fd, scratch = tempfile.mkstemp(dir=directory)
        try:
            actual = hashlib.sha256()
            size = 0
            with os.fdopen(fd, "wb") as file, opener.open(
                    Request(row["url"], headers={"User-Agent": "GAICA-provisioner"}),
                    timeout=row.get("timeout", 120)) as response:
                https_url(response.geturl())
                while chunk := response.read(1024 * 1024):
                    size += len(chunk)
                    if size > maximum:
                        raise ValueError("Download exceeds reviewed size limit")
                    actual.update(chunk)
                    file.write(chunk)
            if actual.hexdigest() != expected:
                raise ValueError("Downloaded artifact SHA-256 mismatch; not installed")
            os.replace(scratch, target)
        finally:
            if os.path.exists(scratch):
                os.unlink(scratch)
    if row.get("executable", False):
        target.chmod(0o755)
    return {"exit_code": 0, "output": "Verified cached artifact" if cached else "Verified HTTPS artifact",
            "artifact_sha256": expected, "path": target.relative_to(root).as_posix(), "cached": cached}


def install(root, row):
    directory = safe_directory(root, destination(row))
    timeout = row.get("timeout", 120)
    kind = row["kind"]
    if kind == "pip-install":
        first = argv_result(root, [sys.executable, "-m", "venv", str(directory)], timeout)
        if first["exit_code"]:
            return first
        interpreter = directory / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        # venv's interpreter may legitimately be a symlink to the host interpreter.
        argv = [str(interpreter), "-m", "pip", "--isolated", "install", "--no-input",
                "--disable-pip-version-check", "--only-binary=:all:", "--index-url", row["index_url"],
                f"{row['package']}=={row['version']}"]
    else:
        argv = ["npm", "install", "--prefix", str(directory), "--ignore-scripts",
                "--no-audit", "--no-fund", "--save-exact", "--registry", row["registry"],
                f"{row['package']}@{row['version']}"]
    result = argv_result(root, argv, timeout)
    return {**result, "path": directory.relative_to(root).as_posix(),
            "package": row["package"], "version": row["version"]}


def execute(root, row, recipes=None):
    validate(row)
    kind = row.get("kind", "command")
    if kind == "command":
        receipt = argv_result(root, resolve_argv(root, row["argv"], recipes or {}),
                              row.get("timeout", 120), row.get("capture_metrics", False),
                              row.get("require_test_counts", False))
        if row.get("require_test_counts") and receipt["exit_code"] == 0:
            validate_test_counts(receipt.get("metrics"))
        return receipt
    if kind == "https-download":
        return download(root, row)
    return install(root, row)


def check_receipt(root, row, receipt):
    """Verify managed downloads remain intact before subsequent workflow execution."""
    if row.get("kind") != "https-download":
        return
    directory = root / destination(row)
    target = directory / row["filename"]
    if (target.is_symlink() or not target.is_file() or not target.resolve().is_relative_to(root)
            or any(p.is_symlink() for p in (directory, *directory.parents)
                   if p != root and p.is_relative_to(root))
            or receipt.get("artifact_sha256") != row["sha256"]
            or receipt.get("path") != target.relative_to(root).as_posix()
            or digest_file(target) != row["sha256"]):
        raise ValueError(f"Provisioned artifact changed or missing: {row['id']}; restore verified bytes before continuing")
