"""Local optional-reference index; canonical Markdown remains authoritative."""
import hashlib
import re
import sqlite3
from pathlib import Path
from gcr_passages import fence_after


def sections(text):
    heading = ""
    lines = []
    fence = None
    for line in text.splitlines(keepends=True):
        if fence is None and re.match(r"^#{1,6}\s+", line):
            if lines:
                yield heading, "".join(lines)
            heading = line.strip()
            lines = []
        lines.append(line)
        fence = fence_after(line, fence)
    if lines:
        yield heading, "".join(lines)


def rebuild(connection, root, paths):
    root = Path(root).resolve(strict=True)
    records = []
    for relative in sorted(set(paths)):
        candidate = root / relative
        path = candidate.resolve(strict=True)
        if not path.is_relative_to(root) or candidate != path or path.suffix.lower() != ".md":
            raise ValueError("Invalid reference path")
        if not path.relative_to(root).parts[:3] == (".claude", "engineering", "references"):
            raise ValueError("Only canonical engineering references are indexed")
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        for heading, body in sections(raw.decode("utf-8")):
            records.append((path.relative_to(root).as_posix(), heading, body, digest))
    with connection:
        connection.execute("CREATE VIRTUAL TABLE IF NOT EXISTS gcr_sections USING fts5(path, heading, body, digest UNINDEXED)")
        connection.execute("DELETE FROM gcr_sections")
        connection.executemany("INSERT INTO gcr_sections VALUES (?, ?, ?, ?)", records)
    return len(records)


def search(connection, query, limit=10):
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("Invalid result limit")
    words = re.findall(r"[^\W_]+", query, flags=re.UNICODE)[:32]
    if not words:
        return []
    expression = " OR ".join('"' + word + '"' for word in words)
    rows = connection.execute(
        "SELECT path, heading, body, digest FROM gcr_sections WHERE gcr_sections MATCH ? "
        "ORDER BY bm25(gcr_sections), path, rowid LIMIT ?", (expression, limit))
    return [dict(zip(("path", "heading", "body", "sha256"), row)) for row in rows]
