"""Reviewed collector execution profiles; byte pinning is not attestation."""
import re
from pathlib import Path, PurePosixPath, PureWindowsPath
from tool_operations import digest_file

HASH = re.compile(r"[0-9a-f]{64}\Z")


def fingerprint(value):
    return isinstance(value, str) and HASH.fullmatch(value) is not None


def relative_path(value):
    return (isinstance(value, str) and bool(value)
            and not any(c in value for c in ("\\", ":", "\x00"))
            and not PurePosixPath(value).is_absolute()
            and all(part not in {"", ".", ".."} for part in value.split("/")))


def validate_entry(identity, entry):
    if not isinstance(entry, dict):
        raise ValueError("Invalid collector provenance: " + identity)
    if set(entry) not in ({"path", "sha256"}, {"path", "sha256", "interpreter"}):
        raise ValueError("Invalid collector provenance: " + identity)
    if not relative_path(entry["path"]) or not fingerprint(entry["sha256"]):
        raise ValueError("Invalid collector path or SHA-256: " + identity)
    if "interpreter" in entry:
        runtime = entry["interpreter"]
        if (not isinstance(runtime, dict) or set(runtime) != {"profile", "path", "sha256"}
                or runtime["profile"] != "python-isolated"
                or not isinstance(runtime["path"], str) or "\x00" in runtime["path"]
                or not (PurePosixPath(runtime["path"]).is_absolute()
                        or PureWindowsPath(runtime["path"]).is_absolute())
                or not fingerprint(runtime["sha256"])):
            raise ValueError("Invalid pinned interpreter: " + identity)


def verify_entry(root, identity, entry, argv):
    validate_entry(identity, entry)
    relative = entry["path"]
    candidate = root
    for part in relative.split("/"):
        candidate = candidate / part
        if candidate.is_symlink():
            raise ValueError("Symlinked collector path: " + identity)
    if not candidate.is_file() or not candidate.resolve().is_relative_to(root):
        raise ValueError("Missing or external collector: " + identity)
    runtime = entry.get("interpreter")
    if runtime is None:
        expected = ["./" + relative]
    else:
        executable = Path(runtime["path"])
        if (not executable.is_absolute() or not executable.is_file()
                or executable.resolve() != executable
                or executable.suffix.lower() in {".cmd", ".bat", ".ps1"}
                or digest_file(executable) != runtime["sha256"]):
            raise ValueError("Pinned interpreter missing, redirected or changed: " + identity)
        expected = [runtime["path"], "-I", "-S", "./" + relative]
    if not isinstance(argv, list) or argv[:len(expected)] != expected:
        raise ValueError("Collector argv does not match reviewed execution profile: " + identity)
    if digest_file(candidate) != entry["sha256"]:
        raise ValueError("Collector fingerprint mismatch: " + identity)
