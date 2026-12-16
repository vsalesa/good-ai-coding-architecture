---
name: deterministic-tooling
description: Choose and use established generators, migration tools, codemods, AST refactorers, linters and other reproducible tools instead of ad hoc code generation when feasible.
---

# Tool-first development and refactoring

For new code AND rework, search for official or approved deterministic tools before writing custom changes. Read the [catalogue](../../engineering/references/skill-tool-catalogue.md) and scaffolding reference. Prefer native IDE/compiler operations, existing project commands, framework generators, schema-to-code tools, formatters, and tested AST-aware migrations over LLM-generated text replacements.

- Inventory the existing commands and tools; check actual versions, compatibility, license, input/output scope, prerequisites and availability. Prefer the already approved toolchain; do not install or run unreviewed external code.
- For each planned step classify the method: generator, codemod/refactor, migration, formatter/fixer, contract generation, test/tool check, or manual implementation. List tool/version, exact reproducible command or operation, input, expected outputs, dry-run capability, diff review, test and rollback. Never fabricate a command: check official docs/installed help. Record rejected alternatives and reason if manual work is necessary.
- No generator execution, auto-fixes, codemods, migrations, scaffolds or application writes until the human approves the plan and tool permissions. Prefer dry-run/preview in an isolated worktree or disposable copy when available; inspect every affected path. Never run destructive database migrations on production by default.
- Prefer deterministic transformations for repetitive structural operations; use model-written code only for domain behavior or when verified tools cannot express the change safely. Do not invent a custom generator to avoid a simple idiomatic change. Reuse an approved tool for subsequent slices; pin versions and inputs in project configuration. Do not run tools with eval-like untrusted inputs.
- Validate reproducibility, idempotence where expected, output diff, API/behavior parity, tests/build/linters and scope. Stop rather than silently fall back to hand editing on a tool failure; document the issue and seek approval for a changed approach when material.

The report must include the tool selection ledger and per-change method, tool/operation or manual exception reason. Tool use is not evidence of architectural correctness.

Under strict v0.8 policy, register newly discovered candidates through add-option and record the mandatory automation/persistence assessment. Prefer approved managed provisioning recipes and the existing run controller instead of creating installer or orchestration code. For a missing deterministic capability, explicitly evaluate a bounded reusable artifact and tests, or document why human/harness reasoning must remain. Read the [deterministic apply reference](../../engineering/references/deterministic-apply.md). Never automatically implement a persistence proposal or remove human oversight on an untested hypothesis.
