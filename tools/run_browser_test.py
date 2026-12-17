"""Compatibility dispatch for historical tools/test_* browser commands."""
from pathlib import Path
import runpy
import sys


def run(entrypoint):
    filename = Path(entrypoint).name
    scripts = Path(__file__).resolve().parents[1] / "tests" / "browser"
    target = scripts / filename
    # Prefer the relocated sibling modules, not the compatibility wrappers.
    sys.path.insert(0, str(scripts))
    try:
        runpy.run_path(str(target), run_name="__main__")
    finally:
        sys.path.pop(0)
