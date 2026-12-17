"""Small curated retrieval benchmark; does not measure actual LLM tokens."""
import argparse
import json
from pathlib import Path
import sqlite3
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".claude/engineering"))
from gcr_context import assemble
from gcr_exact import lookup
from gcr_fusion import fuse
from gcr_index import rebuild, search
from gcr_qmd_project import COLLECTION, QMDProject
from gcr_retrieval import retrieve


def evaluate(root, cases, *, semantic=None, limit=5, budget=2500):
    root = Path(root).resolve(strict=True)
    prefix = root / ".claude/engineering/references"
    paths = sorted(p.relative_to(root).as_posix() for p in prefix.rglob("*.md"))
    full_bytes = sum((root / p).stat().st_size for p in paths)
    records = []
    with sqlite3.connect(":memory:") as connection:
        count = rebuild(connection, root, paths)
        for mode in ("fts5-bm25", "cascade"):
            for case in cases:
                query, expected = case["query"], case["expected"]
                start = time.perf_counter()
                if mode == "fts5-bm25":
                    hits = search(connection, query, limit)
                    source, status = mode, "baseline"
                else:
                    retrieved = retrieve(connection, query, limit=limit,
                                         sufficient=lambda *_: False, semantic=semantic,
                                         exact=lambda q, n: lookup(connection, root, q, n))
                    hits = retrieved["results"]
                    source, status = retrieved["source"], retrieved["status"]
                    if source == "hybrid":
                        hits = fuse(connection, hits, retrieved["semantic_candidates"],
                                    collection=COLLECTION, limit=limit)
                documents = list(dict.fromkeys(Path(hit["path"]).name for hit in hits))
                context = assemble(root, [], hits, budget, query=query)
                rank = documents.index(expected) + 1 if expected in documents else None
                records.append({"mode": mode, "kind": case["kind"], "query": query,
                                "expected": expected, "rank": rank, "source": source, "status": status,
                                "included_expected": any(Path(x["path"]).name == expected for x in context["optional"]),
                                "optional_bytes": context["optional_estimated_tokens"],
                                "latency_ms": round((time.perf_counter() - start) * 1000, 3)})
    summary = {}
    for mode in ("fts5-bm25", "cascade"):
        items = [r for r in records if r["mode"] == mode]
        n = len(items)
        summary[mode] = {"hit_at_k": sum(r["rank"] is not None for r in items) / n,
                         "mrr": sum(1 / r["rank"] if r["rank"] else 0 for r in items) / n,
                         "included_expected_rate": sum(r["included_expected"] for r in items) / n,
                         "mean_optional_bytes": sum(r["optional_bytes"] for r in items) / n,
                         "semantic_calls_completed": sum(r["source"] == "hybrid" for r in items),
                         "semantic_unavailable": sum(r["status"] == "semantic_unavailable" for r in items)}
    return {"cases": len(cases), "sections": count, "documents": len(paths), "limit": limit,
            "optional_budget_bytes": budget, "full_optional_corpus_bytes": full_bytes,
            "semantic_requested": semantic is not None, "summary": summary, "records": records}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--cases", type=Path, default=Path(__file__).with_name("gcr-benchmark-cases.json"))
    parser.add_argument("--qmd", action="store_true", help="Use an already indexed managed QMD backend")
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--budget", type=int, default=2500)
    args = parser.parse_args()
    cases = json.loads(args.cases.read_text(encoding="utf-8"))
    project = QMDProject(args.root) if args.qmd else None
    if project and not project.enabled:
        parser.error("QMD is not enabled; reindex with --enable-qmd first")
    print(json.dumps(evaluate(args.root, cases, semantic=project, limit=args.limit,
                              budget=args.budget), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
