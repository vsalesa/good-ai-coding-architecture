# Enforcement tools and semantics

## Starter versus production
The bundled standard-library Python engine catches concrete HTML embedding/event/style rules, selected literal UI text/attributes and Python syntax, optional absolute import restrictions and size review signals. It does NOT detect all hardcoded UI strings, template syntax, circular imports, design token misuse, deep dependency graphs, or full application correctness.

Use established AST tooling rather than expanding rudimentary regexes:
- [ESLint](https://eslint.org/docs/latest/), [typescript-eslint](https://typescript-eslint.io/), [eslint-plugin-i18next](https://github.com/edvardchen/eslint-plugin-i18next), [Stylelint](https://stylelint.io/), [HTMLHint](https://htmlhint.com/), [dependency-cruiser](https://github.com/sverweij/dependency-cruiser).
- [Ruff](https://docs.astral.sh/ruff/), [Import Linter](https://import-linter.readthedocs.io/), [pytest](https://docs.pytest.org/).
- [ArchUnit](https://www.archunit.org/) for Java; [NetArchTest](https://github.com/BenMorris/NetArchTest) for .NET.
- [Semgrep](https://semgrep.dev/docs/), [jscpd](https://github.com/kucherenko/jscpd), [Tree-sitter](https://tree-sitter.github.io/tree-sitter/) for bespoke analysis; [pre-commit](https://pre-commit.com/).
- [Claude Code hooks](https://code.claude.com/docs/en/hooks), [memory](https://code.claude.com/docs/en/memory), [skills](https://code.claude.com/docs/en/skills), [settings](https://code.claude.com/docs/en/settings).
- Optional discovery leads (not bundled or audited): [Willey Labs agent-skills](https://github.com/willey-labs/agent-skills), [Clean Code Skills](https://github.com/btseee/clean-code-skills), [Matt Pocock skills](https://github.com/mattpocock/skills). Inspect licensing, script behavior, compatibility and source before executing.

Configure commands in policy.json as argv arrays, e.g. {"id":"ruff","argv":["ruff","check","."],"timeout":120}. Never run an unreviewed command or template hook. Test positive/negative fixtures with chosen linters. Treat token/translation checks as stack-specific.

## Hook lifecycle
SessionStart/UserPromptSubmit inject routing and state. PreToolUse denies direct writes to source when approval missing or incomplete, direct known Write/ Edit proposals with new blocking violations, and direct writes to guarded governance files; human can change files manually. PostToolUse audits changed state after supported write/command tools; feedback does not undo changes. PreCompact records/emits outstanding summary; SessionStart and subsequent prompts restore unresolved reports after context reset. Stop runs gate on modified source or unresolved gate, blocks completion with bounded rework; when blocked permanently it persists failure and permits a response explaining it. Subagent hooks provide context/checks where configured. ConfigChange warns about changes; it is not an immutable security boundary.

See official schema for installed version; command hooks use stdin JSON and stdout JSON or exit 2 with stderr where supported. Test hook registration via /hooks and actual Claude Code sessions. Missing hooks are not proof of compliance. CI can use independently controlled policy and a full repository scan.

## Baselines and exceptions
Run audit on existing project, have human review counts and fingerprint locations, commit approved baseline. Starter compares counts of rule+file+normalized snippet, permitting existing debt but blocking additions. It is imperfect (e.g. identical debt replacement and moved code); review diffs and lower baseline allowances as debt disappears. Do not baseline Python syntax failures. More precise AST fingerprints and scoped exceptions may be implemented by the target project's independent gate. Store exceptions with rule, path/symbol, owner, rationale, approval, expiry, compensating checks; no automatic exception application exists in starter.

## Evidence
Report includes source snapshot and configured commands. It does not sign evidence or certify tests/build if commands are absent. Review required stack commands and run test/build separately. Protect policy, decision, baseline, test configuration and CI using branch/ruleset review. Local hooks and approvals are not a sandbox and can be bypassed by other editors or shell processes. Run CI independently with no secrets exposed to untrusted code.

## Multi-harness integration
The installer provides Claude/Codex native configuration and generic Agent Skills projections. Other harnesses must wire the portable JSON bridge or execute the independent gate through their own lifecycle/CI. A fresh full gate can reconcile prior local unresolved gate reports; it does not mark a previous task complete. Concurrent sessions in the same worktree share state; use separate worktrees and independent CI for parallel coding. Evidence snapshots include policy, decision, baseline, routing and validator source as well as scanned source files.
