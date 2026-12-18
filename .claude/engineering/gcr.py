"""GCR CLI. Run with an explicit project root and controller-selected flow."""
import argparse
import json
import sqlite3
import time
from pathlib import Path

from gcr_routes import load_registry, resolve, read_required
from gcr_index import ensure_index, rebuild, reference_paths
from gcr_retrieval import retrieve
from gcr_qmd import QMDAdapter
from gcr_qmd_project import COLLECTION, QMDProject
from gcr_exact import lookup
from gcr_fusion import fuse
from gcr_context import assemble
import gcr_observability


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--database", type=Path)
    parser.add_argument("--skills-root", type=Path, default=Path(".claude/skills"),
                        help="Installed profile skill directory, relative to root")
    commands = parser.add_subparsers(dest="command", required=True)
    reindex = commands.add_parser("reindex")
    reindex.add_argument("--enable-qmd", action="store_true",
                         help="Opt into project-local QMD indexing and model downloads")
    commands.add_parser("stats", help="Summarize locally recorded context retrieval results")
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
    if args.command == "stats":
        try:
            result = gcr_observability.stats(root)
        except (sqlite3.Error, OSError, ValueError):
            result = {"status": "unavailable"}
        print(json.dumps(result))
        return
    project_qmd = QMDProject(root)
    if args.command == "reindex":
        database.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(database) as connection:
            paths = reference_paths(root)
            result = {"indexed_sections": rebuild(connection, root, paths)}
        try:
            if args.enable_qmd or project_qmd.enabled:
                result["qmd_status"] = project_qmd.reindex()
                if project_qmd.last_error:
                    result["qmd_error"] = project_qmd.last_error
        except (OSError, ValueError, TimeoutError):
            result["qmd_status"] = "unavailable"
        print(json.dumps(result))
        return
    started = time.monotonic()
    registry = load_registry(root / ".claude/engineering/routes.json")
    skills_root = root / args.skills_root
    if not skills_root.resolve().is_relative_to(root) or any(
            p.is_symlink() for p in (skills_root, *skills_root.parents) if p != root and p.is_relative_to(root)):
        parser.error("Skills directory must be inside project without symlink components")
    required = read_required(skills_root, resolve(
        registry, flow=args.flow, write=args.write, domains=args.domain, query=args.query))
    collection = args.qmd_collection
    adapter = QMDAdapter(collection=collection) if collection else None
    if adapter is None:
        try:
            if project_qmd.enabled:
                adapter, collection = project_qmd, COLLECTION
        except (OSError, ValueError):
            # A damaged managed state must not prevent lexical retrieval.
            pass
    # Until benchmark calibration, only exact verified hits bypass semantic search.
    if args.budget < 0:
        parser.error("Optional budget must be nonnegative")
    try:
        database.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(database) as connection:
            index_status = ensure_index(connection, root)
            retrieval = retrieve(connection, args.query, sufficient=lambda query, hits: False,
                                 semantic=adapter, exact=lambda query, limit: lookup(
                                     connection, root, query, limit))
            candidates = retrieval["results"]
            if retrieval["source"] == "hybrid":
                candidates = fuse(connection, candidates, retrieval["semantic_candidates"],
                                  collection=collection)
            result = assemble(root, required, candidates, args.budget, query=args.query)
    except (sqlite3.Error, OSError, ValueError):
        # Optional retrieval failures never erase mandatory skill context.
        # Do not replace potentially unrelated or corrupt files automatically.
        index_status = "unavailable"
        retrieval = {"source": "none", "status": "index_unavailable"}
        result = assemble(root, required, [], args.budget)
    result["index_status"] = index_status
    result["retrieval_source"] = retrieval["source"]
    result["retrieval_status"] = retrieval["status"]
    try:
        result["observation"] = gcr_observability.record(root, result, round((time.monotonic() - started) * 1000))
    except (sqlite3.Error, OSError, ValueError):
        result["observation"] = {"status": "unavailable"}
    # JSON on a redirected Windows stdout may otherwise use a legacy code
    # page. ASCII JSON preserves every Unicode code point after decoding.
    print(json.dumps(result, ensure_ascii=True))


if __name__ == "__main__":
    main()
