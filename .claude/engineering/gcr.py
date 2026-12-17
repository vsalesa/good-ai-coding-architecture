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
    parser.add_argument("--database", type=Path)
    parser.add_argument("--skills-root", type=Path, default=Path(".claude/skills"),
                        help="Installed profile skill directory, relative to root")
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
    database = args.database or root / ".hms-state/gcr/index.sqlite"
    if not database.is_absolute():
        database = root / database
    if not database.resolve().is_relative_to(root) or any(
            p.is_symlink() for p in (database, *database.parents) if p != root and p.is_relative_to(root)):
        parser.error("Database must be inside project without symlink components")
    if args.command == "reindex":
        database.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(database) as connection:
            paths = [p.relative_to(root).as_posix() for p in
                     (root / ".claude/engineering/references").rglob("*.md")]
            print(json.dumps({"indexed_sections": rebuild(connection, root, paths)}))
        return
    registry = load_registry(root / ".claude/engineering/routes.json")
    skills_root = root / args.skills_root
    if not skills_root.resolve().is_relative_to(root) or any(
            p.is_symlink() for p in (skills_root, *skills_root.parents) if p != root and p.is_relative_to(root)):
        parser.error("Skills directory must be inside project without symlink components")
    required = read_required(skills_root, resolve(
        registry, flow=args.flow, write=args.write, domains=args.domain, query=args.query))
    adapter = QMDAdapter(collection=args.qmd_collection) if args.qmd_collection else None
    # Until calibrated, lexical sufficiency is not asserted automatically.
    # An explicitly enabled semantic backend is consulted for every query.
    with sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True) as connection:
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
