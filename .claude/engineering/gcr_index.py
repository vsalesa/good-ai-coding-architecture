"""Local optional-reference index; canonical Markdown remains authoritative."""
import hashlib
import json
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


INDEX_VERSION = "2"
REFERENCE_ROOT = Path(".claude/engineering/references")


def reference_paths(root):
    root = Path(root).resolve(strict=True)
    return [p.relative_to(root).as_posix() for p in (root / REFERENCE_ROOT).rglob("*.md")]


def _snapshot(root, paths):
    root = Path(root).resolve(strict=True)
    documents = []
    for relative in sorted(set(paths)):
        candidate = root / relative
        path = candidate.resolve(strict=True)
        if not path.is_relative_to(root) or candidate != path or path.suffix.lower() != ".md":
            raise ValueError("Invalid reference path")
        if not path.relative_to(root).parts[:3] == REFERENCE_ROOT.parts:
            raise ValueError("Only canonical engineering references are indexed")
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        documents.append((path.relative_to(root).as_posix(), raw, digest))
    return documents


def _fingerprint(documents):
    manifest = json.dumps([(path, digest) for path, _, digest in documents], separators=(",", ":"))
    return hashlib.sha256(manifest.encode("utf-8")).hexdigest()


def corpus_fingerprint(root):
    return _fingerprint(_snapshot(root, reference_paths(root)))


def _rebuild(connection, documents):
    records = [(path, heading, body, digest) for path, raw, digest in documents
               for heading, body in sections(raw.decode("utf-8"))]
    with connection:
        connection.execute("CREATE VIRTUAL TABLE IF NOT EXISTS gcr_sections USING fts5(path, heading, body, digest UNINDEXED)")
        connection.execute("CREATE TABLE IF NOT EXISTS gcr_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        connection.execute("DELETE FROM gcr_sections")
        connection.executemany("INSERT INTO gcr_sections VALUES (?, ?, ?, ?)", records)
        connection.executemany("INSERT OR REPLACE INTO gcr_meta VALUES (?, ?)",
                               [("version", INDEX_VERSION), ("corpus", _fingerprint(documents))])
    return len(records)


def rebuild(connection, root, paths):
    return _rebuild(connection, _snapshot(root, paths))


def ensure_index(connection, root):
    """Refresh a missing, legacy or changed FTS index from canonical files."""
    documents = _snapshot(root, reference_paths(root))
    tables = {row[0] for row in connection.execute(
        "SELECT name FROM sqlite_master WHERE name IN ('gcr_meta', 'gcr_sections')")}
    if tables == {"gcr_meta", "gcr_sections"}:
        metadata = dict(connection.execute("SELECT key, value FROM gcr_meta"))
        if metadata.get("version") == INDEX_VERSION and metadata.get("corpus") == _fingerprint(documents):
            return "fresh"
    _rebuild(connection, documents)
    return "rebuilt"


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
