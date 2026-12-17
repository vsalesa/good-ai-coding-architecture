"""Hybrid optional retrieval with injectable semantic backend.

The sufficiency policy is explicit and must be calibrated independently.
Semantic retrieval never determines mandatory routes or permissions.
"""
from gcr_index import search


def retrieve(connection, query, *, sufficient, semantic=None, limit=10, exact=None):
    if exact is not None:
        matches = exact(query, limit)
        if matches:
            return {"source": "exact", "status": "sufficient", "results": matches}
    lexical = search(connection, query, limit)
    if sufficient(query, lexical):
        return {"source": "fts5-bm25", "status": "sufficient", "results": lexical}
    if semantic is None:
        return {"source": "fts5-bm25", "status": "insufficient", "results": lexical}
    try:
        candidates = semantic(query, limit)
    except (OSError, TimeoutError, ValueError):
        return {"source": "fts5-bm25", "status": "semantic_unavailable", "results": lexical}
    # Semantic results are untrusted candidates, not canonical content.
    # A caller must validate paths, hashes and scope before context assembly.
    return {"source": "hybrid", "status": "requires_validation",
            "results": lexical, "semantic_candidates": candidates}
