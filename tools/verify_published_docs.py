"""Verify the deployed documentation against the checked-out source."""
import argparse
import hashlib
import subprocess
import time
from pathlib import Path
from urllib.parse import quote, urlsplit
from urllib.request import urlopen


def verify(base, root, revision):
    def fetch(relative):
        url = base.rstrip("/") + "/" + quote(relative, safe="/") + "?revision=" + revision
        with urlopen(url, timeout=30) as response:
            if response.status != 200 or urlsplit(response.url).netloc != urlsplit(base).netloc:
                raise ValueError(f"Unexpected response for {relative}")
            return response.read()

    if fetch("source-revision.txt").decode().strip() != revision:
        raise ValueError("Published revision differs from expected revision")
    manifest = {}
    for line in fetch("SHA256SUMS").decode().splitlines():
        checksum, name = line.split("  ", 1)
        if not name.startswith("./") or name in manifest:
            raise ValueError("Invalid manifest entry")
        manifest[name] = checksum
    for file in sorted(root.rglob("*")):
        if not file.is_file() or file.name == "SHA256SUMS":
            continue
        relative = file.relative_to(root).as_posix()
        if relative in ("source-revision.txt", "graphviz-version.txt"):
            continue
        expected = hashlib.sha256(file.read_bytes()).hexdigest()
        if manifest.get("./" + relative) != expected:
            raise ValueError(f"Manifest differs from checkout: {relative}")
        if hashlib.sha256(fetch(relative)).hexdigest() != expected:
            raise ValueError(f"Published bytes differ: {relative}")
    print(f"Verified published documentation revision {revision}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--attempts", type=int, default=5)
    args = parser.parse_args()
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    for attempt in range(args.attempts):
        try:
            verify(args.base_url, Path("docs"), revision)
            return
        except (OSError, ValueError) as error:
            print(f"Attempt {attempt + 1}: {error}", flush=True)
            if attempt + 1 == args.attempts:
                raise
            time.sleep(20)
    raise ValueError("At least one attempt is required")


if __name__ == "__main__":
    main()
