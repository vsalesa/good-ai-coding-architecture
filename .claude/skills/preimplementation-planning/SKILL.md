---
name: preimplementation-planning
description: Generate and present an evidence-based visual architecture change report for human review before implementing new architecture or structural rework.
---

# A report before implementation

Strict policy: use the [controller reference](../../engineering/references/executable-workflow.md) instead of the legacy standalone report commands below. The entire candidate matrix and [per-candidate evidence](../../engineering/references/candidate-evidence.md) must pass `workflow.py plan` first; `seal` produces the report and bundle, and the human approves both hashes. Each slice must declare executable `check_ids` and, for tool-driven methods, `operation_ids`.

Prerequisites: architecture-discovery (or architecture-audit + existing-project discovery), skill-discovery, deterministic-tooling, architecture-selection and scaffolding. Perform approved read-only specialist research via Superpowers when available. Do not skip the specialist search merely because an existing decision or memory exists.

1. Capture the original scorecard outside source: `python3 .claude/engineering/scorecard.py capture`. Preserve the original behavior contract and baseline evidence. Do not change application sources to obtain a better report.
2. Copy the [structured plan template](../../engineering/templates/preimplementation-plan.json) to `.hms-state/audit/plan.json`, populate with evidence (not example placeholders). Include current/proposed component graphs, actual skill search and recommendations, Superpowers invocation outcomes, options, selected architecture/scaffold, risks, planned changes with dependencies, deterministic tools and manual exceptions, verification, rollback, measurable targets and unknowns. Follow the [report guide](../../engineering/references/preimplementation-report.md).
3. Run `python3 .claude/engineering/plan_report.py .hms-state/audit/plan.json .hms-state/audit/before.json` and save Markdown as `docs/gaica-preimplementation.md` (or another reviewed project-relative Markdown path). It contains Mermaid diagrams, measured baseline and planned risk charts. Review the rendered result; fix inaccurate maps, missing findings or misleading targets. Keep proposed values explicitly unmeasured.
4. Show the report and recommend only relevant skill installations. Obtain human approval of the report content, architecture, scaffold, tools and scope before implementation. The human records the report path and SHA-256 in decision.json. A changed report invalidates that approval. A new structural task requires a new report/decision, even if an old decision remains approved. Read-only audit and report preparation is allowed without approval.
5. On approval, route approved execution skills, code-rework (for existing code), modular-development, and verification. Use the planned tools; a materially changed approach requires updated report and human review. Keep before/after evidence and handover. Never auto-approve, treat the rendered report as proof of approval, or let Superpowers start implementing before the gate.
