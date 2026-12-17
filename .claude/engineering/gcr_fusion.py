"""Deterministic rank fusion; semantic snippets are never injected directly."""
from pathlib import PurePosixPath
from urllib.parse import unquote, urlsplit


def canonical_path(item, collection):
    value = item.get("file", item.get("path", ""))
    if not isinstance(value, str):
        return None
    if value.startswith("qmd://"):
        uri = urlsplit(value)
        if uri.netloc != collection:
            return None
        value = unquote(uri.path).lstrip("/")
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or not path.parts:
        return None
    prefix = PurePosixPath(".claude/engineering/references")
    if path.parts[:3] != prefix.parts:
        path = prefix / path
    return path.as_posix()


def fuse(connection, lexical, semantic, *, collection, limit=10):
    """Reciprocal rank fusion at document level, canonical sections only."""
    scores, records = {}, {}
    for rank, item in enumerate(lexical, 1):
        path = item["path"]
        if path not in scores:
            scores[path] = 1 / (60 + rank)
        records.setdefault(path, []).append(item)
    seen = set()
    for rank, item in enumerate(semantic, 1):
        path = canonical_path(item, collection)
        if path is None or path in seen:
            continue
        seen.add(path)
        rows = connection.execute(
            "SELECT path, heading, body, digest FROM gcr_sections WHERE path = ? ORDER BY rowid",
            (path,)).fetchall()
        if not rows:
            continue
        scores[path] = scores.get(path, 0) + 1 / (60 + rank)
        if path not in records:
            records[path] = [dict(zip(("path", "heading", "body", "sha256"), row)) for row in rows]
    ordered = sorted(scores, key=lambda path: (-scores[path], path))
    # Round-robin sections to avoid one document consuming every slot.
    result = []
    while ordered and len(result) < limit:
        next_round = []
        for path in ordered:
            if len(result) >= limit:
                break
            result.append(records[path].pop(0))
            if records[path]:
                next_round.append(path)
        ordered = next_round
    return result
