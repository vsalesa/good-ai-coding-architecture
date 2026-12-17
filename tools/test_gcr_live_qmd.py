"""Opt-in real QMD smoke test; intentionally fails if models/CLI are unavailable."""
import argparse
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".claude/engineering"))
from gcr_fusion import canonical_path
from gcr_qmd_project import COLLECTION, QMDProject


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", type=Path, required=True)
    args = parser.parse_args()
    target = args.target.resolve()
    target.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, str(ROOT / "install.py"), "--target", str(target),
                    "--enable-qmd"], check=True)
    project = QMDProject(target)
    query = "How do agent tools use programmatic discovery and invocation?"
    # This is the actual production QMD adapter. No fixture/mocked responses.
    candidates = project(query, 5)
    if not candidates:
        raise RuntimeError("Real QMD returned no candidates")
    with sqlite3.connect(target / ".hms-state/gcr/index.sqlite") as db:
        known = {row[0] for row in db.execute("SELECT DISTINCT path FROM gcr_sections")}
    matched = [path for item in candidates if (path := canonical_path(item, COLLECTION)) in known]
    if not matched:
        raise RuntimeError("QMD result paths did not resolve to canonical reference documents: " +
                           json.dumps([item.get("file", item.get("path")) for item in candidates]))
    cli = target / ".claude/engineering/gcr.py"
    result = json.loads(subprocess.check_output(
        [sys.executable, str(cli), "--root", str(target), "context", "--flow", "audit",
         "--query", query], text=True))
    if result["retrieval_source"] != "hybrid" or not result["required"] or not result["optional"]:
        raise RuntimeError("Live hybrid context has not passed: " + json.dumps(
            {key: result.get(key) for key in ("retrieval_source", "retrieval_status", "index_status")}))
    print(json.dumps({"live_qmd": True, "semantic_candidates": len(candidates),
                      "canonical_matches": matched, "retrieval_source": result["retrieval_source"],
                      "optional_bytes": result["optional_estimated_tokens"]}, indent=2))


if __name__ == "__main__":
    main()
