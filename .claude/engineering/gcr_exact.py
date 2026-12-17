"""Conservative exact lookup before the lexical/semantic cascade."""
from pathlib import PurePosixPath
import re
import unicodedata

from gcr_context import assemble


def normalized(value):
    return " ".join(re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", value).casefold()))


def lookup(connection, root, query, limit):
    """Only unambiguous canonical file names or multiword headings bypass QMD.

    A natural-language query that happens to overlap words is not sufficient.
    A stale or forged record is not sufficient either.
    """
    query = query.strip()
    title = normalized(query)
    rows = connection.execute("SELECT rowid, path, heading FROM gcr_sections ORDER BY rowid").fetchall()
    ids = []
    if query.casefold().endswith(".md"):
        paths = {path for _, path, _ in rows if query.casefold() in
                 (path.casefold(), PurePosixPath(path).name.casefold())}
        if len(paths) == 1:
            ids = [rowid for rowid, path, _ in rows if path in paths]
    elif len(title.split()) >= 2:
        matches = [(rowid, path, heading) for rowid, path, heading in rows
                   if normalized(heading) == title]
        if len(matches) == 1:
            ids = [matches[0][0]]
    candidates = []
    for rowid in ids[:limit]:
        row = connection.execute("SELECT path, heading, body, digest FROM gcr_sections WHERE rowid = ?",
                                 (rowid,)).fetchone()
        candidates.append(dict(zip(("path", "heading", "body", "sha256"), row)))
    if not candidates:
        return []
    budget = sum(len(item["body"].encode("utf-8")) for item in candidates)
    validated = assemble(root, [], candidates, budget)
    if len(validated["optional"]) != len(candidates):
        return []
    return validated["optional"]
