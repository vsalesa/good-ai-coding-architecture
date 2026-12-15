# Optional Superpowers integration

Upstream: [obra/superpowers](https://github.com/obra/superpowers). GAICA does not bundle, install or impersonate Superpowers. Check the actual host's installed skill list and upstream README/marketplace before using names. In Claude Code, the upstream README documents `/plugin install superpowers@claude-plugins-official` and an upstream marketplace alternative. Recommend installation when absent and useful, with permission, not automatically. Follow the host-specific upstream instructions for other harnesses; compatibility is not assumed.

| Phase | Preferred Superpowers skill (if available and approved) | Required evidence |
|---|---|---|
| Discovery | using-superpowers; brainstorming | constraints, alternatives, clarifying decisions |
| Existing behavior / failures | systematic-debugging | observations, reproduction, causes vs hypotheses |
| Architecture design | brainstorming | reviewed alternative designs; provisional user choice |
| Plan after specialist discovery | writing-plans | dependency-ordered slices, commands, tests and rollback |
| After final report approval | executing-plans; test-driven-development | approved changes, tests and actual results |
| Review and handover | requesting-code-review; verification-before-completion | independent review and fresh verification |

Invoke these through the host's supported skill mechanism (e.g. `superpowers:brainstorming` in Claude Code), not fictional tool calls. Provide the project evidence and GAICA constraints. If the skill calls for design approval before planning, obtain a provisional design choice; the final visual report still requires approval before any application writes. Do not let a third-party skill install another dependency, scaffold or execute the plan without authorization. If a skill is missing or incompatible, record not available, recommend installation where appropriate, use GAICA's equivalent workflow and disclose gaps. Do not claim invocation without host evidence. A skill is guidance, not a source of facts or a substitute for deterministic tools.
