---
name: good-ai-coding-architecture
description: Use when planning, creating, modifying, reviewing, debugging or handing over any software repository.
---

# Good AI Coding Architecture router

Human maintainability takes precedence over agent convenience. If the target project has no installed `.claude/engineering/routes.json` and policy, stop before implementation and use the explicit `gaica-setup` skill or the repository installation guide; plugin discovery alone does not configure enforcement. Read the registry at .claude/engineering/routes.json. Load the complete SKILL.md of every applicable route, not merely its description. Re-evaluate the route after discovery and after every failed gate.

- New project: architecture-discovery → architecture-selection → scaffolding → quality-enforcement → modular-development → verification → human-handover.
- Existing project improvements: architecture-audit → code-rework → relevant domain skills → verification → human-handover.
- Any write: modular-development, resource-externalization, quality-enforcement, verification. Add design-patterns and data-contracts when applicable.
- Any memory/context reset: persistent-enforcement, then recover the unfinished route.
- Failed gate: code-rework and quality-enforcement; repeat verification. Do not silently relax the gate.
- No code changes: read-only discovery/review; no unnecessary write gates.

Mandatory: inspect before writing. New projects and significant architecture changes require explicit human selection/approval. Preserve the approved ADR and policy version. Prefer established scaffolds, idiomatic framework capabilities and cohesive modules. Run independent validators and actual tests/build; disclose missing checks. The human can stop work; preserve incomplete state. A model's own assertion is not evidence.
