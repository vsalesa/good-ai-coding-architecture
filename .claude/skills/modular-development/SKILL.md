---
name: modular-development
description: Use when writing or editing application code, separating responsibilities, extracting modules, reducing coupling, or adding features.
---

# Develop for human ownership

Route deterministic-tooling before writing. Use approved reproducible generators, codemods, refactoring/migration tools and formatters whenever safe; document manual exceptions. Before writing inspect existing implementation, identify affected owner, find reusable public interfaces and plan tests. Follow approved architecture and framework conventions. Prefer cohesive feature/domain modules over arbitrary fragmentation.

- Entry points orchestrate and wire dependencies; avoid business logic in bootstraps and visual components.
- Keep business rules independent of UI, persistence and external adapters when complexity warrants it. Choose clear explicit interfaces, descriptive names and typed contracts.
- Apply SOLID, DRY, KISS and YAGNI with judgment. Inject external collaborators explicitly (constructor, function argument or framework-native mechanism); neither every function nor every class needs a DI container.
- Avoid hidden global state, catch-all suppression, magic values, duplicate helpers and needless wrappers.
- Use small reversible changes; inspect diff for abandoned alternatives. Review file/function length and complexity as signals, not hard targets.
- Route resource-externalization for presentation/config, design-patterns for recurring problems, data-contracts for API/persistence, verification for tests.

Whenever an applicable approved scaffold/generator exists, use its convention for adding modules rather than inventing a parallel structure. Update module map, tests and docs. No new debt now with a promise to refactor later.
