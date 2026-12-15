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
- No code changes: read-only discovery/review; no unnecessary write gates.

Mandatory: inspect before writing. For new architectural tasks, discover stack-related skills and recommend necessary installations before planning; use approved Superpowers specialists and deterministic tools first. Present the visual preimplementation report and wait for human approval before structural changes. Recover the report and approval after context resets. New projects and significant architecture changes require explicit human selection/approval. Preserve the approved ADR and policy version. Prefer established scaffolds, idiomatic framework capabilities and cohesive modules. Run independent validators and actual tests/build; disclose missing checks. The human can stop work; preserve incomplete state. A model's own assertion is not evidence.
