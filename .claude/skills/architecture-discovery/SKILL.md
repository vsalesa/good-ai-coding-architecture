---
name: architecture-discovery
description: Use when starting a new project, choosing a technology stack, or researching scaffolding, templates and framework conventions.
---

# Research the ecosystem before implementation

No implementation or template execution before the human chooses an option. Static inspection/read-only research is permitted.

1. Establish target users, features, deployment, runtime, team skills, security, accessibility, localization, performance and maintenance horizon. Ask only for missing consequential constraints.
2. Detect existing language/framework/configuration; do not replace an established stack without approval.
3. Search current first-party documentation, artifact registries, official example repositories and approved internal templates. Read [Scaffolding catalogue](../../engineering/references/scaffolding.md). Verify current releases, licenses, supported runtimes, maintenance, generator scripts/hooks and dependency footprint. Record URLs, dates and immutable versions/tags.
4. Compare at least two viable options when available: minimal native initialization, framework template, organization-grade template. Include keep existing structure/manual scaffold if no fit. Do not invent alternatives.
5. Route architecture-selection and present a selection matrix. Approval must precede application source writes or executing a generator.

Use [decision template](../../engineering/templates/architecture-decision.md): include proposed directories, architecture, generator+version, runtime, testing/CI, dependency/update mechanism, maintenance tradeoffs, risks and recommendation. Explicitly mark gaps when network or reference access is unavailable.
