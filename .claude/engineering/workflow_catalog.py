"""Generate and validate exhaustive, stable research obligations."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from configure import collect
from workflow_evidence import evaluate, ARGUMENT_FIELDS, BASIS, PLACEHOLDERS, text
from automation_assessment import assess, blank, STATUSES, DECISIONS, ARTIFACTS, FIELDS

CORE = Path(__file__).parent
AGENT = "AI agents / RAG"
GENERAL = {
    "architecture": ["MVC", "MVVM", "Layered / N-Tier", "Hexagonal / Clean Architecture",
                     "Vertical Slice Architecture", "Event-driven architecture", "Modular monolith", "Microservices"],
    "design": ["Factory Method", "Builder", "Singleton", "Adapter", "Decorator", "Facade",
               "Strategy", "Observer", "Command"],
    "data_contracts": ["Repository", "DTO", "CQRS", "REST", "GraphQL", "gRPC"],
    "quality": ["SOLID", "DRY", "KISS", "Dependency injection"],
    "discovery": ["Specialist skill search", "Superpowers availability", "Stack-native scaffolds/templates",
                  "AST codemods and migrations", "Existing reference implementation", "Testing and contract tools"],
}
SCAFFOLDS = {
    "cross_stack": ["Retain existing layout", "Minimal native scaffold", "Reviewed reference template",
                    "Cookiecutter", "Copier", "GitHub template repositories"],
    "Python": ["uv init", "PyPA src layout", "Django startproject/startapp", "Full Stack FastAPI Template"],
    "JavaScript / TypeScript web": ["Vite", "create-next-app", "Angular CLI", "create-vue", "Svelte CLI"],
    "Native mobile": ["Native platform starter", "Flutter create", "Expo create-expo-app"],
    "Static web": ["Vite", "Static site generator", "Existing HTML/CSS/JS layout"],
    "Java / Kotlin": ["Maven Archetype", "Spring Initializr", "Gradle Build Init"],
    ".NET": ["dotnet new", "SDK item templates"],
    "Go": ["go mod init"],
    "Rust": ["cargo new", "cargo-generate"],
    "Infrastructure": ["Terraform module structure/registry", "Helm create"],
    "API contracts": ["OpenAPI Generator", "GraphQL Code Generator", "Protocol Buffers"],
    "Data and ML": ["Native package/project template", "Versioned pipeline template"],
    AGENT: ["Framework-native starter", "Native SDK minimal example", "Agent reference implementation"],
}
FRONTEND_PROFILES = {"JavaScript / TypeScript web", "Static web", "Native mobile"}
FRONTEND = {
    "design_systems": ["Retain existing design system", "Material 3", "Apple HIG", "Fluent 2",
                       "Carbon", "Ant Design", "shadcn/ui", "Radix UI"],
    "specialists": ["OpenDesign", "Awesome DESIGN.md", "UI/UX Pro Max", "Impeccable",
                    "Taste Skill", "Anthropic Frontend Design", "Vercel Agent Skills", "Emil Kowalski Skills"],
    "verification": ["WCAG 2.2", "axe-core", "Playwright"],
}
OUTCOMES = {"APPLY", "EVALUATE", "REJECT", "DEFER", "NOT_APPLICABLE"}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode()).hexdigest()


def build(root, profiles=()):
    local = collect(root)
    toolbox = json.loads((CORE / "toolbox.json").read_text())
    tracks = json.loads((CORE / "agent-research-tracks.json").read_text())["tracks"]
    detected = {p["name"] for p in local["profiles"]}
    available = {p["name"]: p for p in toolbox["profiles"]}
    if not set(profiles) <= available.keys():
        raise ValueError(f"Unknown profile; choose from {', '.join(available)}")
    selected = sorted(detected | set(profiles))
    rows = []

    def add(group, candidates, reference):
        for candidate in candidates:
            identity = digest([group, candidate])[:16]
            rows.append({"id": identity, "group": group, "candidate": candidate, "reference": reference})

    for group, candidates in GENERAL.items():
        add(group, candidates, "references/patterns.md" if group != "discovery" else "toolbox.json")
    add("cross_stack/tools", toolbox["cross_stack"]["tools"], "toolbox.json")
    add("cross_stack/scaffolds", SCAFFOLDS["cross_stack"], "references/scaffolding.md")
    for profile in selected:
        add(f"{profile}/scaffolds", SCAFFOLDS.get(profile, []), "references/scaffolding.md")
        for field in ("tools", "patterns"):
            add(f"{profile}/{field}", available[profile][field], "toolbox.json")
    if FRONTEND_PROFILES.intersection(selected):
        for group, candidates in FRONTEND.items():
            add("frontend/" + group, candidates, "references/frontend-design.md")
    if AGENT in selected:
        for track in tracks:
            add("agent/" + track["id"], track["candidates"], track["reference"])
    return {"profiles": selected, "detected": sorted(detected), "queue": rows,
            "catalog_sha256": digest([GENERAL, SCAFFOLDS, toolbox, tracks, FRONTEND])}


def evaluation_contract(mode):
    """Expose controller-owned vocabulary before an agent fills a draft."""
    return {
        "version": 1,
        "mode": mode,
        "immutable": ["id", "group", "candidate", "reference"],
        "decision": sorted(OUTCOMES),
        "argument": {
            "basis": sorted(BASIS - ({"OBSERVED_PROJECT"} if mode == "greenfield" else set())),
            "required": list(ARGUMENT_FIELDS),
        },
        "forbidden_placeholders": sorted(PLACEHOLDERS),
        "automation": {
            "status": sorted(STATUSES),
            "decision": sorted(DECISIONS),
            "artifact_type": sorted(ARTIFACTS),
            "persist_required": ["artifact_type", *FIELDS],
            "rules": [
                "EXISTING/PARTIAL require existing_tool; NONE/NOT_APPLICABLE forbid it",
                "REUSE requires EXISTING or PARTIAL",
                "NOT_APPLICABLE status and decision must agree",
                "NONE requires PERSIST, HARNESS or DEFER",
                "PERSIST requires proposal; other decisions forbid nonempty proposal",
                "Selected tools/scaffolds cannot use NOT_APPLICABLE",
            ],
        },
        "instructions": [
            "Preserve candidate identity and provide distinct substantive argument sections.",
            "APPLY/EVALUATE require next_action; all candidates require source and reason.",
            "Do not invent evidence or tool availability.",
            "Use initial file anchors for rework; greenfield uses structured design arguments.",
            "Validate the draft before advancing; repair only reported invalid candidates.",
        ],
    }


def draft_row(candidate):
    return {**candidate, "decision": "", "source": "", "reason": "", "next_action": "",
            "argument": {"basis": "", **dict.fromkeys(ARGUMENT_FIELDS, "")}, "evidence": [],
            "automation": blank()}


def extension(group, name, reference):
    if group not in {"tools", "skills", "scaffolds", "patterns", "protocols", "design_systems"}:
        raise ValueError("Discovered option group must be tools, skills, scaffolds, patterns, protocols or design_systems")
    name = text(name, "discovered candidate name")
    reference = text(reference, "discovered candidate reference")
    group = "discovered/" + group
    return {"id": digest([group, name])[:16], "group": group, "candidate": name, "reference": reference}


def effective_catalogue(catalogue, extensions):
    queue = list(catalogue["queue"])
    names = {r["candidate"].casefold() for r in queue}
    for row in extensions:
        group = row["group"]
        if not group.startswith("discovered/") or row != extension(group.split("/", 1)[1], row["candidate"], row["reference"]):
            raise ValueError("Discovered candidate identity invalid")
        if row["candidate"].casefold() in names:
            raise ValueError("Discovered candidate already exists in the catalogue")
        queue.append(row)
        names.add(row["candidate"].casefold())
    return {**catalogue, "queue": queue}


def validate(queue, evaluations, *, mode, initial, root=None, evidence_cache=None):
    if not isinstance(evaluations, list):
        raise ValueError("Evaluation must be an array")
    expected = {row["id"]: row for row in queue}
    actual = {}
    arguments = set()
    cache = {} if evidence_cache is None else evidence_cache
    errors = []
    seen = set()
    for index, row in enumerate(evaluations):
        try:
            if not isinstance(row, dict):
                raise ValueError("Candidate must be an object")
            identity = row.get("id")
            if not isinstance(identity, str) or identity in seen:
                raise ValueError(f"Unknown or duplicate candidate: {identity}")
            seen.add(identity)
            identity = row["id"]
            if identity not in expected or identity in actual:
                raise ValueError(f"Unknown or duplicate candidate: {identity}")
            for key in ("group", "candidate", "reference"):
                if row.get(key) != expected[identity][key]:
                    raise ValueError(f"Candidate identity changed: {identity}")
            if row.get("decision") not in OUTCOMES:
                raise ValueError(f"Missing/invalid decision: {identity} {row['candidate']}")
            for key in ("source", "reason"):
                text(row.get(key), f"{key}: {identity} {row['candidate']}")
            if row["decision"] in {"APPLY", "EVALUATE"}:
                text(row.get("next_action"), f"selected candidate action: {identity}")
            try:
                argument, evidence = evaluate(row, mode, initial, root, cache)
                automation = assess(row)
            except (ValueError, KeyError, TypeError, OSError) as exc:
                raise ValueError(f"{identity} {row['candidate']}: {exc}") from exc
            signature = tuple(" ".join(argument[k].casefold().split()) for k in ARGUMENT_FIELDS)
            if signature in arguments:
                raise ValueError(f"Copied argument; give a candidate-specific argument: {identity} {row['candidate']}")
            arguments.add(signature)
            actual[identity] = {**row, "argument": argument, "evidence": evidence, "automation": automation,
                                "next_action": row.get("next_action", "")}
        except (ValueError, KeyError, TypeError, OSError) as exc:
            errors.append(f"/{index}: {exc}")
    if missing := expected.keys() - seen:
        errors.append(f"Missing {len(missing)} candidates; e.g. {sorted(missing)[:5]}")
    if errors:
        raise ValueError("Evaluation validation failed:\n" + "\n".join(errors))
    return [actual[row["id"]] for row in queue]
