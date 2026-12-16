"""Generate and validate exhaustive, stable research obligations."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from configure import collect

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
    if AGENT in selected:
        for track in tracks:
            add("agent/" + track["id"], track["candidates"], track["reference"])
    return {"profiles": selected, "detected": sorted(detected), "queue": rows,
            "catalog_sha256": digest([GENERAL, SCAFFOLDS, toolbox, tracks])}


def validate(queue, evaluations):
    if not isinstance(evaluations, list):
        raise ValueError("Evaluation must be an array")
    expected = {row["id"]: row for row in queue}
    actual = {}
    for row in evaluations:
        identity = row["id"]
        if identity not in expected or identity in actual:
            raise ValueError(f"Unknown or duplicate candidate: {identity}")
        for key in ("group", "candidate", "reference"):
            if row.get(key) != expected[identity][key]:
                raise ValueError(f"Candidate identity changed: {identity}")
        if row.get("decision") not in OUTCOMES:
            raise ValueError(f"Missing/invalid decision: {identity} {row['candidate']}")
        for key in ("source", "reason"):
            if not isinstance(row.get(key), str) or not row[key].strip():
                raise ValueError(f"Missing {key}: {identity} {row['candidate']}")
        if row["decision"] in {"APPLY", "EVALUATE"} and (
                not isinstance(row.get("next_action"), str) or not row["next_action"].strip()):
            raise ValueError(f"Selected candidate needs an action: {identity}")
        actual[identity] = {**row, "next_action": row.get("next_action", "")}
    if missing := expected.keys() - actual.keys():
        raise ValueError(f"Missing {len(missing)} candidates; e.g. {sorted(missing)[:5]}")
    return [actual[row["id"]] for row in queue]
