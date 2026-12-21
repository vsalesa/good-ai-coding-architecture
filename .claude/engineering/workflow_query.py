"""Read-only answers to the questions an agent otherwise writes code to answer.

Named queries (paths, remaining, row) and a dotted-path ``get`` over the controller state: no query
language, no dependency, no write. Output is capped so a broad path cannot flood the context.
"""
from fnmatch import fnmatch
import json

MAX_BYTES = 20000


def _find(rows, ref):
    matches = [r for r in rows if r.get("id") == ref] or [r for r in rows if r.get("candidate") == ref]
    if not matches:
        raise ValueError(f"Unknown candidate {ref!r}; run query remaining or query get --name catalogue.queue")
    if len(matches) > 1:
        raise ValueError(f"{ref!r} matches {len(matches)} candidates; use the id")
    return matches[0]


def row(rows, ref):
    return _find(rows, ref)


def remaining(rows):
    todo = [{"id": r["id"], "group": r["group"], "candidate": r["candidate"]} for r in rows if not r.get("decision")]
    return {"count": len(todo), "rows": todo}


def get(value, dotted):
    node = value
    walked = []
    for part in str(dotted).split("."):
        if isinstance(node, dict) and part in node:
            node = node[part]
        elif isinstance(node, list) and part.isdigit() and int(part) < len(node):
            node = node[int(part)]
        else:
            where = ".".join(walked) or "(top)"
            options = (sorted(node) if isinstance(node, dict) else
                       f"0..{len(node) - 1}" if isinstance(node, list) and node else "nothing below this value")
            raise ValueError(f"No {part!r} at {where}; available: {options}")
        walked.append(part)
    if len(json.dumps(node, ensure_ascii=True)) > MAX_BYTES:
        raise ValueError("Result too large; narrow the path (index a list or pick one key)")
    return node


def files(inventory, pattern, limit=200):
    """Project files from the live inventory: substring (case-insensitive) or glob match, sorted, capped."""
    names = sorted(n for n in inventory if not n.startswith(".hms-state/") and not n.startswith("link:"))
    if pattern:
        wanted = str(pattern).lower()
        names = [n for n in names if wanted in n.lower() or fnmatch(n.lower(), wanted)]
    return {"count": len(names), "files": names[:limit], "truncated": len(names) > limit}


def next_rows(rows, size):
    """The next undecided rows in queue order (size 1 = one by one), with what the model needs to decide."""
    try:
        size = int(size) if size is not None else 1
    except (TypeError, ValueError):
        raise ValueError("query next --name takes a number of rows, e.g. 1 or 5") from None
    if not 1 <= size <= 20:
        raise ValueError("query next --name must be between 1 and 20")
    todo = [r for r in rows if not r.get("decision")]
    return {"left": len(todo), "rows": [{k: r[k] for k in ("id", "group", "candidate", "reference")} for r in todo[:size]]}
