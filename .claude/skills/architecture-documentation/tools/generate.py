"""Generate a static interactive atlas from JSON. Python standard library only."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
from urllib.parse import urlsplit

from model import validate
from render import page, markdown

HERE = Path(__file__).resolve().parent


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key: " + key)
        result[key] = value
    return result


def source_prefix(project_root, output, source_base_url=None):
    if source_base_url is not None:
        url = urlsplit(source_base_url)
        if url.scheme != "https" or not url.hostname or url.username or url.password or url.query or url.fragment:
            raise ValueError("Source base URL must be HTTPS without credentials, query or fragment")
        return source_base_url.rstrip("/") + "/"
    root = Path(project_root).resolve()
    try:
        return Path(os.path.relpath(root, Path(output).resolve())).as_posix() + "/"
    except ValueError:
        # Windows does not support relative paths across drive letters.
        return root.as_uri().rstrip("/") + "/"


def generate(model, project_root, output, source_base_url=None):
    nodes = validate(model, project_root)
    prefix = source_prefix(project_root, output, source_base_url)
    files = {key + ".html": page(model, node, nodes, prefix) for key, node in nodes.items()}
    files["index.html"] = ('<!doctype html><meta charset="utf-8"><title>Architecture atlas</title>'
                           f'<a href="{model["root"]}.html#structure">Open architecture atlas</a>\n'
                           f'<meta http-equiv="refresh" content="0;url={model["root"]}.html#structure">\n') if model["root"] != "index" else files["index.html"]
    files["README.md"] = markdown(model, nodes)
    for asset in ("atlas.css", "flow-layout.js", "svg-export.js", "atlas.js"):
        files[asset] = (HERE / "assets" / asset).read_text(encoding="utf-8")
    files["manifest.json"] = json.dumps({key: hashlib.sha256(value.encode("utf-8")).hexdigest()
                                         for key, value in sorted(files.items())}, indent=2) + "\n"
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("--project-root", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--source-base-url", help="HTTPS repository file URL prefix for published source links")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        model = json.loads(args.model.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
        files = generate(model, args.project_root, args.output, args.source_base_url)
        if args.check:
            drift = [name for name, value in files.items()
                     if not (args.output / name).is_file()
                     or (args.output / name).read_bytes() != value.encode("utf-8")]
            if drift:
                raise ValueError("Generated output drift: " + ", ".join(drift))
        else:
            args.output.mkdir(parents=True, exist_ok=True)
            for name, value in files.items():
                target = args.output / name
                if target.is_symlink():
                    raise ValueError("Refusing symlink output: " + name)
                target.write_bytes(value.encode("utf-8"))
        print(json.dumps({"status": "ok", "files": len(files), "checked": args.check}))
        return 0
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(json.dumps({"status": "error", "message": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
