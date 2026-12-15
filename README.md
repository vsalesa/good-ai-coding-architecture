# Good AI Coding Architecture (v0.2)

A multi-harness project-level kit in English: fourteen routed Agent Skills, a referenced architecture/scaffolding catalogue, a portable starter quality gate, optional lifecycle hooks and a legacy-code rework workflow. The aim is code an independent human can understand, change, test and operate.

## Installation

Choose a harness explicitly; the default remains Claude for compatibility:

```bash
python3 install.py --target /path/to/repository --harness claude --enable-hooks
python3 install.py --target /path/to/repository --harness codex --enable-hooks --github-ci
python3 install.py --target /path/to/repository --harness all --dry-run
```

See [multi-harness installation](docs/harnesses.md) for all seven profiles, custom harness paths, the portable callback bridge and independent enforcement. Claude and Codex native configuration is opt-in. Other profiles use instructions/skills plus the standalone quality gate unless a native adapter is implemented. No harness executable is required for installation.

Python 3.10+ and Git recommended. The hooks use a POSIX-compatible shell and python3 (WSL/macOS/Linux). Inspect the code/config before enabling it. This archive is a project installer, not a global memory import.

1. Extract the archive outside the target repository.
2. Run python3 install.py --target /path/to/repository (creates .claude/skills, .claude/engineering, adds a concise CLAUDE.md integration and gitignore entries; refuses conflicts, preserves existing decision/policy/baseline).
3. Review .claude/engineering/policy.json, routes.json and all scripts; then run the same installer with --enable-hooks, before modifying the installed defaults. If existing files differ later, merge settings manually; the installer refuses to overwrite. Verify actual registration with /hooks and test on a disposable project.
4. Ask Claude to use /good-ai-coding-architecture (or ask it to read the router directly) and describe the project. For a legacy project start with /architecture-audit and /code-rework. The router specifies mandatory dependent skills; native model routing is assisted, not guaranteed.
5. For new projects, require a read-only discovery and architecture/scaffold selection. For existing projects, approve retention or migration first. Record explicit approval and choices in .claude/engineering/decision.json as a human; template starts pending. Add an ADR using templates/architecture-decision.md.
6. Run python3 .claude/engineering/quality.py audit. For existing code, review findings and intentionally record approved blocking-debt fingerprint counts as baseline.json (do not baseline syntax failures). Before implementation configure actual stack-native lint, test, build and dependency checks in policy.json, with reviewed command argv arrays. See references/enforcement.md.
7. Run python3 .claude/engineering/quality.py check. A starter PASS is not full maintainability or test certification. Adapt the example CI workflow and protect policy/validator/test changes with human review and required CI.
8. For existing-code rework, capture behavior, plan incremental slices, run tests/gate, correct regressions, and document human handover.

## Structure

- .claude/skills/ — 14 SKILL.md directories; the good-ai-coding-architecture router is the entry point.
- .claude/engineering/routes.json — routes plus trigger hints; all skills represented.
- .claude/engineering/references/ — scaffolding, architecture/design/data/quality patterns and standards, enforcement tools.
- .claude/engineering/templates/ — decision record, persistent task state, handover scorecard.
- .claude/engineering/quality.py — independent audit/check engine.
- .claude/engineering/hooks.py — optional Claude lifecycle hook adapter; state in .hms-state/.
- .claude/engineering/policy.json / decision.json / baseline.json — reviewed policies, approval and existing debt.
- install.py and harnesses.json — profile-aware installer and declarative profile catalogue, not a network downloader.
- .claude/engineering/harness_api.py — portable JSON event bridge for other harnesses.
- docs/harnesses.md — compatibility and custom integration guide.
- examples/architecture-gate.yml — starter GitHub Actions workflow; install explicitly with --github-ci.
- tests/ — runnable starter-engine and integration tests.
- CLAUDE.integration.md — compact persistent router instructions.

## Commands in the target repository

python3 .claude/engineering/quality.py audit

python3 .claude/engineering/quality.py check

## Important limitations

The validator is a starter, not a comprehensive semantic architecture engine. HTML checks use HTMLParser, including default checks for literal button/label/option/title/legend text and accessibility-related attributes. Template interpolation markers are only a heuristic; validate resource keys using actual framework tooling. Configure html_ui_literals with human approval for legitimate static content; Python syntax and optional absolute-import rules use AST. Hardcoded UI text, JSX/Vue styles, CSS tokens, circular dependencies, full complexity and duplication require stack-specific tooling from the catalogue. It does not automatically implement all named design patterns or decide when they are appropriate. File length is only a review signal.

Hooks are local guardrails, not security boundaries. Direct Write and recognized unambiguous Edit proposals are checked; shell, patch and other writes are inspected afterwards. Native hook coverage differs by harness. Other tools, excluded files and non-source file types need CI review. The installer cannot prove that a human authored approval records or that a user cannot bypass hooks. Protect governance files, CI and required status checks in the hosting platform. Context reminder and persistent gate state do not capture all conversation details; maintain task-state and ADRs. A BLOCKED state is not acceptance. Do not run untrusted template scripts. Third-party links are reference entry points; some need rechecking in the target ecosystem.

The suite is a tested starter for local Python validators, profile installation and simulated hook payloads, not a live-tested model integration; validate native event support against the installed version, including Windows shell path behavior. No third-party skills or tools are vendored; references are provided for review. Tests of actual model compliance with every skill are not exhaustive.
