"""Documented native tool preferences, not runtime discovery or permission grants."""
import argparse
import json
from pathlib import Path

REGISTRY = Path(__file__).with_name("native_capabilities.json")
COMMON = (
    "For an actual human choice, use the native selection tool if advertised and permitted, "
    "batch related choices within its schema, recommend an option and wait for the real answer. "
    "Do not ask delegated decisions. If unavailable, explicitly say so and ask concisely in text "
    "when interactive; if required input cannot be obtained, stop dependent work. "
    "Never infer approval, override host permissions or replace final sealed approval. "
    "Use advertised progress tools for multi-step work without replacing GAICA workflow state."
)

def profiles():
    return json.loads(REGISTRY.read_text(encoding="utf-8"))["profiles"]


def profile_name(harness):
    name = str(harness).lower().removeprefix("generic:")
    return name if name in profiles() else "generic"


def preference(harness):
    return profiles()[profile_name(harness)]


def reminder(harness):
    name = profile_name(harness)
    entry = preference(name)
    selection = ", ".join(entry["selection"]) or "host-advertised interactive tool"
    progress = ", ".join(entry.get("progress", []))
    return (f" Native tools ({name}): selection={selection}."
            + (f" Progress={progress}." if progress else "")
            + " " + entry["constraint"] + " " + COMMON)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--harness", help="Actual host surface (omit to list all)")
    args = parser.parse_args()
    output = {"profile": profile_name(args.harness), **preference(args.harness),
              "guidance": reminder(args.harness)} if args.harness else profiles()
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
