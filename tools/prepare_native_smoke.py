"""Prepare an empty, disposable fixture; never launch a model or request credentials."""
import argparse
from pathlib import Path
import subprocess
import sys

KIT = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", required=True, type=Path)
    parser.add_argument("--harness", choices=("claude", "codex"), required=True)
    args = parser.parse_args()
    root = args.target.resolve()
    if root.exists() and (not root.is_dir() or any(root.iterdir())):
        parser.error("Choose a new or empty disposable directory")
    root.mkdir(parents=True, exist_ok=True)
    # Do not place an isolated fixture inside another repository.
    parent = subprocess.run(["git", "-C", str(root), "rev-parse", "--show-toplevel"],
                            capture_output=True, text=True)
    if parent.returncode == 0:
        parser.error("Choose a directory outside an existing Git repository")
    subprocess.run(["git", "init", "--quiet", str(root)], check=True)
    subprocess.run([sys.executable, str(KIT/"install.py"), "--target", str(root),
                    "--harness", args.harness, "--enable-hooks"], check=True)
    print("Fixture prepared:", root)
    print("Follow docs/native-smoke-test.md using your authenticated host; no model was launched.")

if __name__ == "__main__":
    main()
