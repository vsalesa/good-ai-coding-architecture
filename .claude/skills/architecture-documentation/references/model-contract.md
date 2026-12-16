# Canonical architecture model and acceptance contract

This is a portable specification, not an implemented schema or test runner.

## Model

- Components: stable ID, globally unique normalized title, description (one or two concise functional sentences), type, status, destination, source references.
- Subsystems: canonical component ID, ordered named layers (each with distinct ID/title), component references, explicit flow nodes and edges. Group titles must not duplicate component titles. Parent/child names must differ. Shared components may occur in multiple views by reference.
- Flow edges: source, target, transition kind, optional condition; include failure/blocked paths where implemented. A flow occurrence may reference a canonical component multiple times if the behavior requires it.
- Type tokens: human (purple), agent/LLM (ochre), knowledge (teal), deterministic engine/tool (blue), verification/gate (rose), artifact/state/infrastructure (slate). Adapt actual palette to project design system while maintaining contrast, text labels and consistent semantics.
- Status: implemented, in-progress, planned, reference (a documented external or conceptual candidate, not an implemented or promised capability); use explicit text and optionally a dashed outline for future elements. Do not rely on color alone.

## Acceptance checks

| ID | Criterion | Verification |
|---|---|---|
| AD-01 | Canonical identity and semantic names | Reject duplicate IDs, normalized names, parent/child repetitions and placeholders. |
| AD-02 | Visible descriptions and types | Reject missing descriptions, unknown types/status and missing destinations. |
| AD-03 | Dual-view coverage | Every nonterminal subsystem has structural and flow models; terminal details have source references or explicit planned status. |
| AD-04 | Navigable graphs | Validate every component reference, group link, flow endpoint and published destination; reject hierarchy cycles and orphaned subsystems. |
| AD-05 | Consistent rendering | Both views use identical card design tokens and canonical descriptions; only layout and connectors differ. |
| AD-06 | Accessible drill-down | Test click/tap/keyboard activation, visible focus, breadcrumb/home navigation, deep links, back/forward and mode preservation. |
| AD-07 | Responsive layout | Test desktop and mobile, including Android and iOS browser viewports; no clipped text, overlap or unusably small controls. |
| AD-08 | Architectural truth | Review references against actual source and validate flow conditions against real transitions. |
| AD-09 | Reproducibility | Regenerate, detect drift, audit links and check published revision. |
| AD-10 | Fallback | Provide equivalent linked textual documentation for non-interactive contexts. |

Implement deterministic checks wherever possible. Human review remains necessary for semantic correctness unless independent evidence can establish it. Do not claim these checks pass until they have run.
