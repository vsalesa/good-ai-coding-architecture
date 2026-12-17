"""GCR CLI. Run with an explicit project root and controller-selected flow."""
import argparse
import json
import sqlite3
from pathlib import Path

from gcr_routes import load_registry, resolve, read_required
from gcr_index import rebuild
from gcr_retrieval import retrieve
from gcr_qmd import QMDAdapter
from gcr_fusion import fuse
from gcr_context import assemble


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--database", type=Path, required=True)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("reindex")
    context = commands.add_parser("context")
    context.add_argument("--flow", required=True)
    context.add_argument("--write", action="store_true")
    context.add_argument("--domain", action="append", default=[])
    context.add_argument("--query", required=True)
    context.add_argument("--budget", type=int, default=2500)
    context.add_argument("--qmd-collection")
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    if args.command == "reindex":
        args.database.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(args.database) as connection:
            paths = [p.relative_to(root).as_posix() for p in
                     (root / ".claude/engineering/references").rglob("*.md")]
            print(json.dumps({"indexed_sections": rebuild(connection, root, paths)}))
        return
    registry = load_registry(root / ".claude/engineering/routes.json")
    required = read_required(root / ".claude/skills", resolve(
        registry, flow=args.flow, write=args.write, domains=args.domain, query=args.query))
    adapter = QMDAdapter(collection=args.qmd_collection) if args.qmd_collection else None
    # Until calibrated, lexical sufficiency is not asserted automatically.
    # An explicitly enabled semantic backend is consulted for every query.
    with sqlite3.connect(args.database.resolve().as_uri() + "?mode=ro", uri=True) as connection:
        retrieval = retrieve(connection, args.query, sufficient=lambda query, hits: False,
                             semantic=adapter)
        candidates = retrieval["results"]
        if retrieval["source"] == "hybrid":
            candidates = fuse(connection, candidates, retrieval["semantic_candidates"],
                              collection=args.qmd_collection)
        result = assemble(root, required, candidates, args.budget)
    result["retrieval_source"] = retrieval["source"]
    result["retrieval_status"] = retrieval["status"]
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
