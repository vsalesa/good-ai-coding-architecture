---
name: good-ai-coding-architecture
description: Use when planning, creating, modifying, reviewing, debugging or handing over any software repository.
---

# Good AI Coding Architecture router

Human maintainability takes precedence over agent convenience. If the target project has no installed `.claude/engineering/routes.json` and policy, stop before implementation and use the explicit `gaica-setup` skill or the repository installation guide; plugin discovery alone does not configure enforcement. Read the registry at .claude/engineering/routes.json. Load the complete SKILL.md of every applicable route, not merely its description. Re-evaluate the route after discovery and after every failed gate.

- New project: architecture-discovery → skill-discovery → architecture-selection → scaffolding → deterministic-tooling → preimplementation-planning → human approval → quality-enforcement → modular-development → verification → human-handover.
- Existing project improvements: architecture-audit → architecture-discovery → skill-discovery → architecture-selection → scaffolding → deterministic-tooling → preimplementation-planning → human approval → code-rework → verification → human-handover.
- Any write: deterministic-tooling, modular-development, resource-externalization, quality-enforcement, verification. Add design-patterns and data-contracts when applicable.
- AI agent, RAG, LLM or multi-agent project: load ai-agent-architecture during configuration, before architecture selection and preimplementation-planning.
- Any memory/context reset: persistent-enforcement, then recover the unfinished route.
- Failed gate: code-rework and quality-enforcement; repeat verification. Do not silently relax the gate.
- Architecture documentation, diagrams or atlas: load architecture-documentation; use the same canonical model for clickable structural and flow views.
- No code changes: read-only discovery/review; no unnecessary write gates.

Mandatory: inspect before writing. For new architectural tasks, discover stack-related skills and recommend necessary installations before planning; use approved Superpowers specialists and deterministic tools first. Present the visual preimplementation report and wait for human approval before structural changes. Recover the report and approval after context resets. New projects and significant changes require exact final human approval; the autonomy policy determines which design choices require a separate question. Preserve the approved ADR and policy version. Prefer established scaffolds, idiomatic framework capabilities and cohesive modules. Run independent validators and actual tests/build; disclose missing checks. The human can stop work; preserve incomplete state. A model's own assertion is not evidence.

## Mandatory executable workflow (strict policy)

When `require_workflow` is enabled, configure human-reviewed commands, run `python3 .claude/engineering/workflow.py init` (declare intended profiles) or resume with `status`. Research each generated candidate in the draft matrix using approved specialist skills; record source, rationale, explicit disposition and structured evidence. Rework requires at least one verified initial file anchor per option; greenfield requires a candidate-specific argument. Follow [candidate evidence rules](../../engineering/references/candidate-evidence.md). Run `plan` to validate every candidate before drafting the structured plan; `seal` creates the exact report/bundle for human approval. After approval, start only the required slice, run its approved deterministic operations, verify through the controller, then finish the independent gate. A missing candidate or failed command blocks progression. See [controller reference](../../engineering/references/executable-workflow.md). Never self-approve or bypass the controller; pause with durable state if human research or approval is needed.

In v0.8, register discovered options using add-option, complete each automation assessment, and use the generated draft, dossier and backlog rather than manually formatting them. Prefer run after approval for consecutive deterministic provisioning/generator/verification steps; it stops for manual work. See the [deterministic apply reference](../../engineering/references/deterministic-apply.md).

## Contract-first structured generation

Before generating or editing the evaluation JSON, consume the contract returned by workflow init, or run `python3 .claude/engineering/workflow.py contract` when resuming. Read its vocabulary, immutable fields, conditional requirements and instructions before producing values. For greenfield, explicitly declare intended technology profiles at init (including agent profile when applicable); do not infer that an empty inventory means no intended stack. Use the generated draft, preserve canonical identity, and generate only semantic fields. Never guess enum values or fabricate evidence. Use only the contract’s `add_option_groups` when registering options. Check each row against the contract before submission. Run `status` before `plan`. For invalid mutable string fields, save a JSON patch envelope `{draft_sha256, patches: [{op: "replace", path, value}]}` under `.hms-state/audit/` and run `workflow.py repair --patch PATH`; use exact diagnosed paths and current hash. For a single JSON fence or trailing comma, try `workflow.py repair --syntax SHA256`. The controller revalidates the full draft before saving and allows at most three repair attempts per task. Never rewrite accepted rows, guess missing evidence, reset to bypass the budget or ask the user to repair routine JSON. Escalate unresolved structural/semantic errors; stop on exhausted budget. Tell the user in plain language the current phase, progress, next step and only decisions that genuinely require them. This does not replace independent controller validation or human approval.

When entering PLANNING, consume `plan_contract` from plan (or `workflow.py contract` on resume) before editing the generated plan, including policy-owned check/operation IDs and impact tags. Report a real missing check definition as a human decision, not a JSON formatting problem.

## Configurable decision autonomy

Before init, inspect `workflow.py autonomy` and use the human-selected mode; do not modify the policy on the agent's behalf. In automatic/critical, make delegated design choices with evidence without asking unnecessary questions; in all mode, present every recorded choice in batches. After completing the draft, run `workflow.py review` and present HUMAN_REVIEW questions and alternatives, then seal. Human-only acknowledgement of exact required decision IDs and final sealed approval is mandatory in every mode. Show delegated decisions in the dossier for later review. Follow the [decision autonomy reference](../../engineering/references/decision-autonomy.md).
