"""Scope portable CI conservatively; web CI is always required.

An unknown, shared, deleted/renamed-to-unknown or runtime path requires
the complete portability matrix. CI routing changes alone do not change
runtime behavior; their policy tests run in the scope job itself.
"""
import argparse
import os
import subprocess
from pathlib import PurePosixPath

WEB_OR_ROUTING = frozenset({
    "HANDOFF.md",
    ".claude/skills/architecture-documentation/SKILL.md",
    "docs/architecture/source/gde-component-examples.json",
    "docs/architecture/source/gde-section-examples.json",
    "tests/test_architecture_documentation.py",
    "tools/test_gde_browser.py",
    "tools/test_mobile_atlas.py",
    # GEX is a static educational site and its local catalog checks.
    # Shared builders, runtime code and unknown new files remain fail-closed.
    "docs/architecture/gex/index.html",
    "docs/architecture/gex/explorer.css",
    "docs/architecture/gex/explorer.js",
    "docs/architecture/source/explorer-scenarios.json",
    "docs/architecture/source/explorer-activation.json",
    "docs/architecture/source/explorer-contracts.json",
    "tools/validate_explorer_contracts.py",
    "tests/test_explorer_contracts.py",
    "tools/build_explorer_activation.py",
    "tests/test_explorer_activation.py",
    "docs/architecture/source/interaction-use-cases.json",
    "tools/validate_explorer.py",
    "tools/validate_interaction_cases.py",
    "tools/test_gex_browser.py",
    "tools/run_browser_test.py",
    "tests/test_browser_test_runner.py",
    "tests/browser/README.md",
    "tests/browser/test_mobile_atlas.py",
    "tests/browser/test_gde_browser.py",
    "tests/browser/test_gex_browser.py",
    "tests/test_guided_explorer.py",
    "tests/test_interaction_cases.py",
    ".github/workflows/portable-architecture-tools.yml",
    "tools/ci_portability_scope.py",
    "tests/test_ci_portability_scope.py",
})
WEB_ASSETS = ".claude/skills/architecture-documentation/tools/assets/"


def is_web_or_routing(path: str) -> bool:
    return path in WEB_OR_ROUTING or (
        path.startswith(WEB_ASSETS)
        and PurePosixPath(path).suffix in {".css", ".js"}
    )


def requires_portability(paths: list[str]) -> bool:
    # Empty/unknown diff is intentionally full, never a skipped check.
    return not paths or any(not is_web_or_routing(path) for path in paths)


def changed_paths(base: str, head: str) -> list[str]:
    # No rename detection: both a removed and added path must be classified.
    if not base or base == "0" * 40:
        raise ValueError("no usable base revision")
    result = subprocess.run(
        ["git", "diff", "--name-only", "-z", "--no-renames", base, head, "--"],
        check=True, stdout=subprocess.PIPE,
    )
    return [os.fsdecode(path) for path in result.stdout.split(b"\0") if path]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="")
    parser.add_argument("--head", default="HEAD")
    args = parser.parse_args()
    try:
        paths = changed_paths(args.base, args.head)
        required = requires_portability(paths)
        print("Changed paths:", repr(paths))
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        print(f"Unable to classify changes; running full matrix: {error}")
        required = True
    result = "true" if required else "false"
    print(f"portability={result}")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            output.write(f"portability={result}\n")


if __name__ == "__main__":
    main()
