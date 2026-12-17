"""Conservative context selection; never grants workflow authorization."""
import json
import re
from pathlib import Path


def load_registry(path):
    registry = json.loads(Path(path).read_text(encoding="utf-8"))
    if registry.get("schema_version") != 1:
        raise ValueError("Unsupported route registry version")
    return registry


def resolve(registry, *, flow, write, domains=(), query=""):
    """Return full required skill IDs in registry order.

    Flow and write applicability must come from the caller/controller.
    Trigger matches are additive, never a substitute for mandatory routes.
    """
    if type(write) is not bool:
        raise ValueError("write must be a boolean")
    flows = registry["flows"]
    if flow is not None and flow not in flows:
        raise ValueError("Unknown flow")
    if write and flow is None:
        raise ValueError("Write requires an explicit flow")
    selected = {}
    def add(ids, reason):
        for skill in ids:
            if not isinstance(skill, str) or not re.fullmatch(r"[a-z0-9-]+", skill):
                raise ValueError("Invalid skill ID")
            selected.setdefault(skill, []).append(reason)
    if flow is not None:
        add(flows[flow], "flow:" + flow)
    if write:
        add(registry["always_for_code"], "write")
    for domain in domains:
        if domain not in registry["domain_flows"]:
            raise ValueError("Unknown domain")
        add(registry["domain_flows"][domain], "domain:" + domain)
    for skill, phrases in registry["triggers"].items():
        if any(re.search(r"(?<!\w)" + re.escape(p.casefold()) + r"(?!\w)", query.casefold()) for p in phrases):
            add([skill], "trigger")
    return [{"skill": skill, "reasons": reasons} for skill, reasons in selected.items()]


def read_required(skills_root, selection):
    """Load entire selected skill bodies; missing files fail closed."""
    root = Path(skills_root).resolve(strict=True)
    result = []
    for entry in selection:
        skill = entry["skill"]
        if not re.fullmatch(r"[a-z0-9-]+", skill):
            raise ValueError("Invalid skill ID")
        path = root / skill / "SKILL.md"
        if path.parent.is_symlink() or path.is_symlink():
            raise ValueError("Symlinked skill")
        result.append({**entry, "content": path.read_text(encoding="utf-8")})
    return result
