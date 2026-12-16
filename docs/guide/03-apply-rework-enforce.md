# 03 · Apply, audit, rework and enforce

> **GAICA v0.6:** for fresh installations, follow the [strict executable workflow](06-executable-workflow.md) for mandatory candidate decisions, sealed approvals and ordered slices. Standalone approval/report examples below describe the legacy approval-only gate; research and architecture guidance still applies.

[Field manual index](README.md) | [Previous: configure](02-configure-and-plan.md) | [Next: agentic systems](04-agentic-systems.md)

![Governance and independent enforcement](diagrams/gate.png)

## 1. Implementation after explicit approval

The agent reads the active plan, decision, report digest, routes and policy from the project. Apply the smallest coherent slice with its referenced behavior IDs, tool commands, input/output and rollback. Preserve user edits. Prefer native scaffolds, generators, AST migration/codemods, schema generators or IDE/compiler refactors to repetitive manual changes. Preview when supported in an isolated worktree; run approved exact commands with pinned versions, inspect diff. Reject output that changes contracts without authorization.

### Example: Python package

- Configuration: existing Python/pytest; choose minimal `src/` package layout or vetted template after comparison. Use existing dependency manager and pinned project commands.
- Layout concept: entrypoints for CLI/API, application/service modules, domain rules, adapters/storage, config/resources, tests, docs.
- Implementation: generator for skeleton only when approved; typed contracts and tests; formatter/linter and import boundary checks. No generic DI container or class layers unless justified. Externalize config via typed settings and localization files; no secrets in repo.

### Example: legacy webpage rework

- BEFORE: preserve existing page and feature flows; count embedded and inline rules; capture actual browser interactions when allowed.
- Plan: retain framework, split markup, styles, externalized content and event modules. Tool candidate: AST-aware codemod if grammar and migration proven; if not, justify small reviewed manual extraction. Use browser tests and static scanner.
- Slice: move styles and event handlers without changing appearance, binding or functionality; use translation/resource keys without hardcoded UI. Extract client business logic to small owner modules. Keep one public behavior per existing contract, not one artificial function per line.
- Verification: actual interactions, accessibility and build, same-scope scorecard comparison; confirm no code moved under exclusions. Do not claim parity from a screenshot or lower line count alone.

### Example: Java / .NET enterprise app

- Discover existing Maven archetypes or .NET templates and organization standards; evaluate layered vs hexagonal vs slices by domain boundaries.
- Use actual OpenRewrite/Roslyn recipes or approved compiler refactors for repeatable package/API changes after checking versions and previews.
- Validate API contract changes, DTO/repository boundary tests, migration rollback, dependency build and CI; don't migrate production DB silently.

## 2. Behavior first

Distinguish:
- Characterization tests preserve existing externally observable behavior and should pass on original code. If missing, inspect safe original/reproducible fixture, then add approved tests before product behavior changes.
- Regression tests reproduce a bug and should fail before fix and pass after.
- Contract tests check APIs, data, CLI outcomes, authorization and expected errors.
- Nonfunctional tests check relevant latency, accessibility, security, performance and reproducibility.

Record conditions and actual outcomes, including failing, skipped and unavailable checks. Store source/fixture hashes and commands securely. Do not change assertions or ignore tests to make progress appear good. Rework is not new feature scope.

## 3. What the independent engine enforces

Run:

```bash
python3 .claude/engineering/quality.py audit
python3 .claude/engineering/quality.py check
```

| Status | Meaning | Next action |
|---|---|---|
| AUDIT | Read-only starter findings | Analyze, preserve ledger, configure real checks |
| BLOCKED | Missing or invalid human approval/report, or exhausted workflow in hooks | Obtain correct review or resolve blocker, never auto-approve |
| FAIL | New blocking findings or configured command failed | Route code-rework; reproduce and correct root cause |
| VALIDATOR_ERROR | Required validation could not run | Repair environment/tooling or report blocked |
| PASS | Configured checks passed for observed snapshot | Review actual behavior contracts and handover; no broader claim |

Starter checks cover selected HTML inline styles/events/embedded code/literal UI labels, Python parsing and configured Python import boundary rules; file/function lengths are review signals. JS/TS, Vue, JSX, i18n completeness, circular dependencies, semantic complexity, API behaviors and environment need stack-native rules. Use real lint, type, architecture, test/build commands in policy, e.g. Ruff, pytest, ESLint, TypeScript, ArchUnit or NDepend/appropriate open analyzer as applicable. Define commands and timeouts explicitly; never run untrusted scripts as part of audit without review.

Human-owned baseline allowances bind fingerprints and counts, preventing a new identical occurrence from being hidden. Review and reduce allowed debt explicitly. Do not add a fingerprint to avoid rework. Policy/report changes invalidate related evidence. New-install report gate verifies path, marker and SHA-256; it does not verify human identity, correctness of report prose, coverage of a new task by old approval or tool execution provenance.

## 4. Hooks, context reset and generic integration

With `--enable-hooks` in supported profiles, lifecycle events re-inject routing context, deny recognized application direct writes when the decision/report approval is missing or changed, detect prospective new starter violations for recognized text edits, capture audit evidence after changes and enforce bounded retry/failure at completion. Local state restores unresolved gate after session restart. Shell/unknown edits can bypass direct prevention, so external check and CI remain essential.

For Claude/Codex: inspect host trust/registration and actual event versions. For other harnesses: follow the [harness API](../harnesses.md), map lifecycle events and enforce the bridge's returned `decision`. Example generic request:

```json
{"event":"pre_tool","session_id":"fixture-task","harness":"custom","tool_name":"Write","tool_input":{"file_path":"app.py","content":"print('example')"}}
```

Run target-local `harness_api.py` as a subprocess with JSON stdin; handle `deny`, `rework`, `blocked` and `continue`. Never treat missing/malformed response or nonzero handler result as pass. Retain session ID, restore state and validate actual file snapshot. For project governance edits request human action outside the tool.

A blocked direct write does not prove malicious shell writes are prevented. Use separate filesystem permissions and CI branch protection for higher assurance. A stop hook should allow a read-only discovery session to end normally; acceptance applies to work done, not every conversational turn.

## 5. Before and after verification

```bash
python3 .claude/engineering/scorecard.py capture > .hms-state/audit/after.json
python3 .claude/engineering/scorecard.py compare .hms-state/audit/before.json .hms-state/audit/after.json --reject-new-findings
```

Review status, raw by rule and added/removed occurrence counts (path-based fingerprints can change on file moves), unchanged/added/removed files, lines, effective counts (only compared if baseline same), and policy/validator/scope changes. If scope differs, remeasure original and revised with same reviewed scope, not fake deltas. The comparison says `acceptance: NOT_EVALUATED` because actual behavior and human review matter.

Tool methods should be auditable through commands, versions, input hashes, diff and tests, not inferred from code style. If a tool fails do not silently substitute ad hoc coding; record the reason, choose approved alternative, update material plan and reapprove as necessary.

## 6. Handover checklist

- [ ] Source and modules documented by feature/ownership, dependencies and interfaces.
- [ ] External config, text, styles/assets and secrets have clear owners and mechanisms.
- [ ] Reproducible setup/build/test and required versions.
- [ ] Reviewed original and final capture, behavior ledger, independent lint/tests/build, remaining debt.
- [ ] Rollback and operational diagnostics; commit/diff and human reviewer references.
- [ ] Another developer can locate and change a feature without the AI.
- [ ] No unresolved required failures; otherwise status explicitly BLOCKED/UNVERIFIED.

Use [rework evidence template](../../.claude/engineering/templates/rework-evidence.md) and [handover template](../../.claude/engineering/templates/handover.md).
