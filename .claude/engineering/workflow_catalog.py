"""Generate and validate exhaustive, stable research obligations."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from configure import collect
from workflow_evidence import evaluate, ARGUMENT_FIELDS, SHORT_ARGUMENT, BASIS, PLACEHOLDERS, text, initial_hash, anchor_required, span_bounds
from automation_assessment import assess, blank, STATUSES, DECISIONS, ARTIFACTS, FIELDS

CORE = Path(__file__).parent
AGENT = "AI agents / RAG"
FULL_ARGUMENT = {"APPLY", "EVALUATE", "DEFER"}  # decisions that must carry the 4-part argument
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
# Groups skipped only for declared narrow-scope intents; any uncertain or broad
# intent keeps them. Exclusions are recorded in the sealed catalogue, and
# add-option can still register an excluded candidate.
CONDITIONAL = {"design": {"small_feature", "local_fix", "review"}}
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
EXTENSION_GROUPS = {"tools", "skills", "scaffolds", "patterns", "protocols", "design_systems"}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode()).hexdigest()


def build(root, profiles=(), intent="unspecified"):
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

    excluded = []
    for group, candidates in GENERAL.items():
        if intent in CONDITIONAL.get(group, ()):
            excluded.append({"group": group, "candidates": list(candidates),
                             "reason": f"declared intent {intent}: narrow scope, not researched"})
            continue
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
    result = {"profiles": selected, "detected": sorted(detected), "queue": rows,
              "catalog_sha256": digest([GENERAL, SCAFFOLDS, toolbox, tracks, FRONTEND, sorted(
                  (group, sorted(intents)) for group, intents in CONDITIONAL.items())])}
    if excluded:
        result["excluded"] = excluded
    return result


def evaluation_schema(mode):
    """Draft schema; semantic and receipt validation remain controller-owned."""
    def obj(properties, required=None):
        return {"type": "object", "properties": properties,
                "required": list(properties) if required is None else required,
                "additionalProperties": False}

    string = {"type": "string"}
    substantive = {"type": "string", "minLength": 1}
    enum = lambda values: {"type": "string", "enum": sorted(values)}
    proposal = obj({"artifact_type": enum(ARTIFACTS),
                    **{key: substantive for key in FIELDS}})
    automation = obj({"status": enum(STATUSES), "decision": enum(DECISIONS),
                      "reason": substantive, "existing_tool": string,
                      "proposal": {"oneOf": [proposal, obj({})]}})
    automation["allOf"] = [
        {"if": {"properties": {"decision": {"const": "PERSIST"}}},
         "then": {"properties": {"proposal": proposal}},
         "else": {"properties": {"proposal": obj({})}}},
        {"if": {"properties": {"status": {"enum": ["EXISTING", "PARTIAL"]}}},
         "then": {"properties": {"existing_tool": substantive}},
         "else": {"properties": {"existing_tool": {"const": ""}}}},
    ]
    anchor = obj({"path": substantive, "kind": enum({"lines", "file"}),
                  "observation": substantive,
                  "start_line": {"type": "integer", "minimum": 1},
                  "end_line": {"type": "integer", "minimum": 1}},
                 ["path", "kind", "observation"])
    anchor["allOf"] = [{"if": {"properties": {"kind": {"const": "lines"}}},
                        "then": {"required": ["start_line", "end_line"]}}]
    row = obj({**{key: substantive for key in ("id", "group", "candidate", "reference")},
               "decision": enum(OUTCOMES), "source": substantive, "reason": substantive,
               "next_action": string,
               "argument": obj({"basis": enum(BASIS - ({"OBSERVED_PROJECT"} if mode == "greenfield" else set())),
                                **{key: string for key in ARGUMENT_FIELDS}}, ["basis"]),
               "evidence": {"type": "array", "items": anchor,
                            "minItems": 0},
               "automation": automation})
    row["allOf"] = [{"if": {"properties": {"decision": {"enum": ["APPLY", "EVALUATE"]}}},
                     "then": {"properties": {"next_action": substantive}}},
                    # Only REJECT and NOT_APPLICABLE may use the short form (basis alone; the row reason is the motive).
                    {"if": {"properties": {"decision": {"enum": sorted(FULL_ARGUMENT)}}, "required": ["decision"]},
                     "then": {"properties": {"argument": {"required": list(ARGUMENT_FIELDS), "properties": {
                         key: substantive for key in ARGUMENT_FIELDS}}}}}]
    if mode == "rework":
        # Rework rows cite a project file unless NOT_APPLICABLE on a non-project basis.
        row["allOf"].append({"if": {"properties": {"decision": {"const": "NOT_APPLICABLE"},
                                                   "argument": {"properties": {"basis": {"enum": sorted(BASIS - {"OBSERVED_PROJECT"})}},
                                                                "required": ["basis"]}},
                                    "required": ["decision", "argument"]},
                             "else": {"properties": {"evidence": {"minItems": 1}}}})
    return {"$schema": "https://json-schema.org/draft/2020-12/schema",
            "type": "array", "items": row}


def evaluation_contract(mode):
    """Expose controller-owned vocabulary before an agent fills a draft."""
    return {
        "version": 2,
        "mode": mode,
        "schema": evaluation_schema(mode),
        "immutable": ["id", "group", "candidate", "reference"],
        "add_option_groups": sorted(EXTENSION_GROUPS),
        "available_profiles": sorted(p["name"] for p in json.loads((CORE / "toolbox.json").read_text())["profiles"]),
        "decision": sorted(OUTCOMES),
        "argument": {
            "basis": sorted(BASIS - ({"OBSERVED_PROJECT"} if mode == "greenfield" else set())),
            "required": list(ARGUMENT_FIELDS),
            "required_for": sorted(FULL_ARGUMENT),
            "short_form": "REJECT and NOT_APPLICABLE rows may carry only argument.basis; the row reason is the motive.",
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
    if group not in EXTENSION_GROUPS:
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


class EvaluationValidationError(ValueError):
    """Machine-readable diagnostics with backward-compatible human messages."""

    def __init__(self, diagnostics):
        self.diagnostics = diagnostics
        super().__init__("Evaluation validation failed:\n" + "\n".join(
            f"{item['path']}: {item['message']}" if item["path"] else item["message"]
            for item in diagnostics))


def validate(queue, evaluations, *, mode, initial, root=None, evidence_cache=None):
    from workflow_schema import diagnostics as schema_diagnostics, draft_view
    row_schema = evaluation_schema(mode)["items"]
    if not isinstance(evaluations, list):
        raise EvaluationValidationError([{"path": "", "code": "invalid_type",
                                          "message": "Evaluation must be an array"}])
    expected = {row["id"]: row for row in queue}
    actual = {}
    arguments = set()
    cache = {} if evidence_cache is None else evidence_cache
    errors = []
    seen = set()

    def report(path, code, message):
        errors.append({"path": path, "code": code, "message": str(message)})

    for index, row in enumerate(evaluations):
        path = f"/{index}"
        if not isinstance(row, dict):
            report(path, "invalid_type", "Candidate must be an object")
            continue
        identity = row.get("id")
        if not isinstance(identity, str) or identity in seen or identity not in expected:
            report(path + "/id", "invalid_identity", f"Unknown or duplicate candidate: {identity}")
            continue
        seen.add(identity)
        before = len(errors)
        errors.extend(schema_diagnostics(row_schema, draft_view(row), path))
        for key in ("group", "candidate", "reference"):
            if row.get(key) != expected[identity][key]:
                report(path + "/" + key, "immutable_field",
                       f"Candidate identity changed: {identity}. {key} must stay {expected[identity][key]!r} "
                       "(see catalogue.queue in .claude/engineering/workflow/state.json). "
                       "Never rewrite the draft: fix only this row with repair.")
        decision = row.get("decision")
        if not isinstance(decision, str) or decision not in OUTCOMES:
            report(path + "/decision", "invalid_enum", f"Missing/invalid decision: {identity}")
        for key in ("source", "reason", * (("next_action",) if decision in ("APPLY", "EVALUATE") else ())):
            try:
                text(row.get(key), key)
            except ValueError as exc:
                report(path + "/" + key, "invalid_text", exc)
        arg = row.get("argument")
        if isinstance(arg, dict):
            basis = arg.get("basis")
            if not isinstance(basis, str) or basis not in BASIS or (mode == "greenfield" and basis == "OBSERVED_PROJECT"):
                report(path + "/argument/basis", "invalid_enum", "Invalid argument basis for project mode")
            short = decision in SHORT_ARGUMENT and all(arg.get(key) in (None, "") for key in ARGUMENT_FIELDS)
            for key in () if short else ARGUMENT_FIELDS:
                try:
                    text(arg.get(key), "argument." + key)
                except ValueError as exc:
                    report(path + "/argument/" + key, "invalid_text", exc)
        auto = row.get("automation")
        if isinstance(auto, dict):
            for key, allowed in (("status", STATUSES), ("decision", DECISIONS)):
                value = auto.get(key)
                if not isinstance(value, str) or value not in allowed:
                    report(path + "/automation/" + key, "invalid_enum", "Invalid automation " + key)
            fields = ["reason"]
            if auto.get("status") in ("EXISTING", "PARTIAL"):
                fields.append("existing_tool")
            for key in fields:
                try:
                    text(auto.get(key), "automation." + key)
                except ValueError as exc:
                    report(path + "/automation/" + key, "invalid_text", exc)
            if auto.get("decision") == "PERSIST":
                proposal = auto.get("proposal")
                if isinstance(proposal, dict):
                    kind = proposal.get("artifact_type")
                    if not isinstance(kind, str) or kind not in ARTIFACTS:
                        report(path + "/automation/proposal/artifact_type", "invalid_enum", "Invalid artifact type")
                    for key in FIELDS:
                        try:
                            text(proposal.get(key), "automation.proposal." + key)
                        except ValueError as exc:
                            report(path + "/automation/proposal/" + key, "invalid_text", exc)
                else:
                    report(path + "/automation/proposal", "invalid_type", "Proposal must be an object")
        anchors = row.get("evidence")
        if not isinstance(anchors, list):
            report(path + "/evidence", "invalid_type", "Evidence must be an array")
        elif anchor_required(row, mode) and not anchors:
            report(path + "/evidence", "required", "Rework requires initial file evidence")
        elif isinstance(anchors, list):
            for anchor_index, anchor in enumerate(anchors):
                anchor_path = path + "/evidence/" + str(anchor_index)
                if not isinstance(anchor, dict):
                    report(anchor_path, "invalid_type", "Evidence anchor must be an object")
                    continue
                try:
                    initial_hash(initial, anchor.get("path"))
                except (ValueError, TypeError) as exc:
                    report(anchor_path + "/path", "invalid_anchor_path", exc)
                kind = anchor.get("kind")
                if kind not in ("lines", "file"):
                    report(anchor_path + "/kind", "invalid_enum", "Evidence kind must be lines or file")
                try:
                    text(anchor.get("observation"), "file observation")
                except ValueError as exc:
                    report(anchor_path + "/observation", "invalid_text", exc)
                if kind == "lines":
                    try:
                        span_bounds(anchor)
                    except ValueError as exc:
                        report(anchor_path, "invalid_span", exc)
        try:
            argument, evidence = evaluate(row, mode, initial, root, cache)
        except (ValueError, KeyError, TypeError, OSError) as exc:
            report(path, "invalid_evidence_or_argument", exc)
        try:
            automation = assess(row)
        except (ValueError, KeyError, TypeError, OSError) as exc:
            report(path + "/automation", "invalid_automation", exc)
        if len(errors) != before:
            continue
        signature = tuple(" ".join(argument[k].casefold().split()) for k in ARGUMENT_FIELDS) if "premise" in argument else None
        if signature is not None and signature in arguments:
            report(path + "/argument", "duplicate_argument", f"Copied argument; give a candidate-specific argument: {identity}")
            continue
        if signature is not None:
            arguments.add(signature)
        actual[identity] = {**row, "argument": argument, "evidence": evidence, "automation": automation,
                            "next_action": row.get("next_action", "")}
    if missing := expected.keys() - seen:
        report("", "missing_candidates", f"Missing {len(missing)} candidates; e.g. {sorted(missing)[:5]}")
    if errors:
        raise EvaluationValidationError(errors)
    return [actual[row["id"]] for row in queue]
