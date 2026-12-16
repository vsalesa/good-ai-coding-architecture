"""Capture the complete file inventory of an operator-prepared artifact.

The root must be a curated, immutable snapshot on a trusted host, not a live
agent-writable checkout. No Git configuration, ignore patterns or agent policy
are consulted. This is integrity checking, not an OS sandbox.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import stat
import sys
import unicodedata

from evidence_attestation import fingerprint, require
from workflow_catalog import digest

MAX_ENTRIES = 100_000
MAX_BYTES = 1024 * 1024 * 1024
MAX_DEPTH = 64
CHUNK = 1024 * 1024


def ordinary(info):
    return not (stat.S_ISLNK(info.st_mode) or
                getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0))


def portable_name(name):
    require(bool(name) and not any(c in name for c in '<>:"/\\|?*')
            and not any(ord(c) < 32 or 0xD800 <= ord(c) <= 0xDFFF for c in name)
            and not name.endswith((" ", ".")) and not PureWindowsPath(name).is_reserved(),
            "Nonportable artifact entry: " + repr(name))
    return unicodedata.normalize("NFC", name).casefold()


def metadata(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns, info.st_nlink)


def file_digest(path, before, budget):
    require(before.st_nlink == 1, "Hard-linked artifact file: " + str(path))
    require(before.st_size <= budget, "Artifact byte limit exceeded")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    fd = os.open(path, flags)
    with os.fdopen(fd, "rb") as stream:
        opened = os.fstat(stream.fileno())
        require(metadata(opened) == metadata(before) and stat.S_ISREG(opened.st_mode),
                "Artifact entry changed before reading: " + str(path))
        h, size = hashlib.sha256(), 0
        while chunk := stream.read(CHUNK):
            size += len(chunk)
            require(size <= budget and size <= before.st_size, "Artifact changed or byte limit exceeded")
            h.update(chunk)
        require(size == before.st_size and metadata(os.fstat(stream.fileno())) == metadata(before)
                and metadata(path.lstat()) == metadata(before), "Artifact entry changed during reading")
    return f"{before.st_mode & 0o111}:{h.hexdigest()}", size


def capture(root):
    root = Path(root).absolute()
    info = root.lstat()
    require(ordinary(info) and stat.S_ISDIR(info.st_mode), "Expected an ordinary artifact directory")
    root = root.resolve(strict=True)
    require(metadata(root.lstat()) == metadata(info), "Artifact root changed")
    result, count, used = {}, 0, 0

    def visit(directory, depth):
        nonlocal count, used
        require(depth <= MAX_DEPTH, "Artifact directory depth limit exceeded")
        before = directory.lstat()
        require(ordinary(before) and stat.S_ISDIR(before.st_mode)
                and before.st_dev == info.st_dev, "Unexpected artifact directory or filesystem")
        names = set()
        with os.scandir(directory) as entries:
            for entry in entries:
                count += 1
                require(count <= MAX_ENTRIES, "Artifact entry limit exceeded")
                normalized = portable_name(entry.name)
                require(normalized not in names, "Ambiguous artifact path: " + entry.name)
                names.add(normalized)
                path = directory / entry.name
                current = path.lstat()
                require(ordinary(current) and current.st_dev == info.st_dev,
                        "Linked or external artifact entry: " + str(path))
                if stat.S_ISDIR(current.st_mode):
                    visit(path, depth + 1)
                elif stat.S_ISREG(current.st_mode):
                    value, size = file_digest(path, current, MAX_BYTES - used)
                    used += size
                    result[path.relative_to(root).as_posix()] = value
                else:
                    raise ValueError("Nonregular artifact entry: " + str(path))
        require(metadata(directory.lstat()) == metadata(before), "Artifact directory changed during capture")

    visit(root, 0)
    require(result, "Empty artifact inventory")
    return dict(sorted(result.items()))


def verify_snapshot(root, expected_sha256):
    require(fingerprint(expected_sha256), "Invalid reviewed inventory fingerprint")
    inventory = capture(root)
    require(digest(inventory) == expected_sha256, "Artifact inventory differs from reviewed snapshot")
    return inventory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--expected-sha256", help="Protected GAICA canonical inventory digest")
    args = parser.parse_args()
    try:
        inventory = (verify_snapshot(args.root, args.expected_sha256)
                     if args.expected_sha256 is not None else capture(args.root))
        print(json.dumps(inventory, ensure_ascii=False, sort_keys=True))
        return 0
    except (OSError, ValueError, TypeError) as error:
        print(json.dumps({"status": "blocked", "reason": str(error)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
