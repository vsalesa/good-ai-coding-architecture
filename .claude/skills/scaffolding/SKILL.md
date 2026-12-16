---
name: scaffolding
description: Use when initializing repositories or generating modules, packages, services, components, migrations or API contracts from templates.
---

# Apply approved scaffolding reproducibly

Use decision record and [tool catalogue](../../engineering/references/scaffolding.md). If missing, route architecture-discovery and architecture-selection. Never silently choose or execute a candidate.

1. Inspect source, exact version/tag/commit, license, generator arguments, generated dependencies, install scripts/hooks, network and secrets. Review scripts before running; use a clean isolated temporary directory with least privilege.
2. Generate into an empty staging directory, not an existing dirty repository. Record reproducible command and template inputs (no secrets).
3. Inspect proposed tree and diff; run baseline install/build/test using approved tooling. Remove only unnecessary sample/demo content. Confirm dependency lockfiles and generated-vs-source boundaries.
4. Integrate with preserved files only after review. Do not overwrite user changes or existing instructions. Record template provenance and future update process.
5. Configure quality-enforcement and tests before feature expansion.

For new modules use framework-native generators where they fit approved architecture. Reject templates baking in unneeded infrastructure, inline resources or opaque custom frameworks. When upgrading Copier/templates, stage conflicts and verify behavior before merging. Never blindly regenerate the whole application.

In the strict workflow, use dedicated approved provision slices for pinned pip/npm scaffolders or HTTPS hash-verified tool artifacts; use the existing generator through declared argv and managed tool references. Use the [deterministic apply reference](../../engineering/references/deterministic-apply.md). No provisioning before human approval.
