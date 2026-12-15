# Existing application rework example

Request: "Restructure this working single-file Python/HTML application without changing behavior."

Routes: good-ai-coding-architecture → architecture-audit → code-rework → resource-externalization → modular-development → verification → human-handover.

1. Read-only inspect launch/deployment, git status, file and route map. Record smoke tests and screenshots of the original output, existing violations, and data formats.
2. Compare retain existing conventional structure with a modular feature layout; obtain approval. Do not re-scaffold over existing code.
3. Example slice: extract CSS into a stylesheet and JavaScript into a module using unchanged DOM ids, event semantics and asset loading. Replace labels with existing translation resources/template interpolation. Preserve accessible names.
4. Verify before/after UI, API and data behavior; run target tests, gate and build; compare baseline counts. Never treat a syntax-only check as behavioral proof.
5. Extract domain/application service from UI one responsibility at a time; introduce no speculative dependency injection container. Remove obsolete duplicates only when consumers are verified.
6. If a violation remains, attach its rule/path and corrective action to task state; loop until tests/gate pass or BLOCKED. Report scope and unresolved regressions.
