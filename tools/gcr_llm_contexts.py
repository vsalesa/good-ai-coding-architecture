"""Generate comparable LLM contexts from the canonical GAICA runtime corpus."""
from pathlib import Path
import sqlite3
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".claude/engineering"))
from gcr_context import assemble
from gcr_exact import lookup
from gcr_fusion import fuse
from gcr_index import rebuild, reference_paths, search
from gcr_qmd_project import COLLECTION
from gcr_retrieval import retrieve
from gcr_routes import load_registry, read_required, resolve

VARIANTS = ("all-markdown", "fts5-bm25", "qmd-direct", "gcr-lexical", "gcr-hybrid")


def read_markdown(root, path):
    if path.resolve(strict=True) != path or not path.is_relative_to(root) or path.suffix != ".md":
        raise ValueError("Noncanonical benchmark Markdown path")
    return path.relative_to(root).as_posix(), path.read_bytes().decode("utf-8")


def render(documents):
    return "\n\n".join(f"--- SOURCE: {path} ---\n{body}" for path, body in documents)


def build_inputs(root, cases, *, semantic=None, direct_semantic=None, limit=5, budget=2500,
                 skills_root=Path(".claude/skills")):
    root = Path(root).resolve(strict=True)
    skill_dir = root / skills_root
    if skill_dir.resolve(strict=True) != skill_dir or not skill_dir.is_relative_to(root):
        raise ValueError("Noncanonical benchmark skills directory")
    refs = reference_paths(root)
    all_files = sorted([root / path for path in refs] + list(skill_dir.rglob("*.md")))
    full = [read_markdown(root, path) for path in all_files]
    registry = load_registry(root / ".claude/engineering/routes.json")
    with sqlite3.connect(":memory:") as db:
        rebuild(db, root, refs)
        for case in cases:
            query = case["question"]
            required = read_required(skill_dir, resolve(registry, flow=case["flow"],
                                     write=case.get("write", False), domains=case.get("domains", []), query=query))
            mandatory = [(str((skill_dir / item["skill"] / "SKILL.md").relative_to(root)),
                          item["content"]) for item in required]
            for variant in VARIANTS:
                start = time.perf_counter()
                status = "ready"
                source = variant
                docs = full if variant == "all-markdown" else mandatory
                try:
                    if variant == "fts5-bm25":
                        hits = search(db, query, limit)
                    elif variant == "qmd-direct":
                        if direct_semantic is None:
                            raise ValueError("Full QMD baseline not configured")
                        hits = fuse(db, [], direct_semantic(query, limit), collection=COLLECTION, limit=limit)
                    elif variant in ("gcr-lexical", "gcr-hybrid"):
                        if variant == "gcr-hybrid" and semantic is None:
                            raise ValueError("QMD not configured")
                        result = retrieve(db, query, sufficient=lambda *_: False,
                                          semantic=semantic if variant == "gcr-hybrid" else None,
                                          exact=lambda q, n: lookup(db, root, q, n), limit=limit)
                        source = result["source"]
                        if result["status"] == "semantic_unavailable":
                            raise ValueError("QMD retrieval unavailable")
                        hits = result["results"]
                        if source == "hybrid":
                            hits = fuse(db, hits, result["semantic_candidates"],
                                        collection=COLLECTION, limit=limit)
                    if variant != "all-markdown":
                        optional = assemble(root, required, hits, budget, query=query)["optional"]
                        docs = mandatory + [(item["path"], item["body"]) for item in optional]
                    context = render(docs)
                except (OSError, ValueError, TimeoutError):
                    # An unavailable semantic variant is never silently counted as a lexical result.
                    if variant not in ("qmd-direct", "gcr-hybrid"):
                        raise
                    status, context, docs = "unavailable", "", []
                yield {"case_id": case["id"], "variant": variant, "question": query,
                       "status": status, "retrieval_source": source,
                       "context": context, "context_bytes": len(context.encode("utf-8")),
                       "source_paths": list(dict.fromkeys(path for path, _ in docs)),
                       "retrieval_ms": round((time.perf_counter() - start) * 1000, 3),
                       "terms": case.get("terms", [])}
