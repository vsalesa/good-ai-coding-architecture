# GAICA — Development handoff

Updated (UTC, ISO 8601): 2026-12-16T11:51:50.304Z. Repository: vsalesa/good-ai-coding-architecture.
Active functional branch: feature/independent-evidence. Parallel documentation branch: feature/gde-flow-fidelity (PR #7). Last known main: 359ae7d.
Last implementation commit before this checkpoint: 12ed6f0.

## Resume procedure
Read this file, inspect current branch HEAD and compare with main. Inspect CI and any open PRs. Reconcile newer commits before editing; never reset to this checkpoint. Continue pending work autonomously, in coherent tested batches. Update this file at each meaningful checkpoint, recording actual commits, test results, blockers and next action. No artificial maximum or minimum number of changes (Alph's separate ten-change rule does not apply). Do not report unexecuted tests as passing.

## Completed
- Design systems, UI/UX skills, design contract and executable enforcement previously implemented.
- Responsive atlas and mobile navigation previously implemented; verify deployed state.
- Quantitative acceptance evaluator: .claude/engineering/verification_quality.py.
- GAICA_METRICS stdout protocol, finite numeric values, duplicate keys/records rejection, size limit, min/max thresholds.
- Integration tests in tests/test_verification_quality.py, including metrics beyond log truncation, invalid metrics, legacy compatibility, passing/failing thresholds and duplicate metric receipts (2cabe63).
- 8e2a6ea: expose capture_metrics in command review preview.
- 79bbeb0: regression tests for default, explicit and invalid capture policy.
- 0d3b5ba: reject duplicate mapped visual receipts even for non-quantitative checks.

## Current pending work (authoritative; historical entries below are audit history)
0. GDE parallel work: PR #6 merged at 359ae7d; all post-merge workflows including public Pages verification 49781942913 succeeded. PR #7 feature/gde-flow-fidelity remains open at 6ae04d0. Maintain /architecture/gde/ staging; preserve original route until maintainer accepts parity. Continue original arrow semantics, depth of subsystem descriptions, meaningful group drill-down, exact anchors, SVG export, mobile parity and distribution. Inspect latest PR #7 and its HANDOFF before merging; reconcile concurrent checkpoint edits.
1. Portable collector and GDE tests passed Linux/Windows/macOS; PR #5 merged to main 9c06138, PR #6 post-merge portable run 49781942930 passed.
2. Functional track: independent Ed25519 verifier and SQLite one-time ledger passed real OpenSSL tests at 02440e2 (CI 49783637733; Python 3.10/3.12 and browser/documentation jobs green, 125 tests on 3.12 including ten cryptographic/ledger tests). Added acceptance_contract.py to derive a challenge-free expectation from externally reviewed sealed bundle, policy bytes and independently captured inventory, requiring full quantitative frontend coverage and pinned provenance. Tests include artifact substitutions, omitted checks, duplicate policy IDs, conflicting repeated criteria and end-to-end issuance/signature/acceptance. Next verify exact new head CI, reconcile PR #7, implement independently controlled measurement runner and signer boundary, trusted inventory capture, dependency provenance, key custody and external mandatory release gate. Never equate local COMPLETE, stateless verified, ledger accepted or fully isolated measurement. Update canonical GVE atlas and published documentation after integration.
3. Complete planning integration, generalize verification across domains and implement progressive removal of human supervision.
4. Update documentation and skills/routing as applicable, validate, integrate into main and verify live GitHub Pages for each stable increment.
5. After functional roadmap, reconcile and resume refactor/repository-architecture (checkpoint c1e4fc9); reorganize Python, tests, configuration, tools, resources, docs, imports and governance checks. Workflow Studio remains deferred.

## Current limitations
Main merge 359ae7d: GAICA tests 49781942755, portable 49781942930, Pages 49781942913 all succeeded. GDE flow fidelity PR #7 separate. Independent evidence baseline 02440e2 passed GAICA tests and documentation; portable run 49783637693 was queued. New acceptance-contract adapter and end-to-end test not yet verified. Review inputs and inventory must be independently controlled, not inferred from agent COMPLETE. Ed25519 verification assumes trusted provider/key and genuine independent measurements; SQLite single-use consumption assumes protected durable storage and clock, not rollback resistance. No runner isolation, signer or enforced external acceptance gate yet. Python flags are not OS sandboxing or dependency attestation.

## User preferences
Continue without repeatedly asking permission for routine development. Modular code, no unnecessary inline/hardcoded logic. Maintain documentation and mobile UX (Android/iOS look and feel). Report completed/pending/next, actual evidence and blockers. 

## Historical checkpoint log (not current task ordering)
- a59d122: validate approved command configuration digest when supplied.
- 009df4b: finish stamps command_sha256; completion validates against current approved commands.
- Existing persisted visual receipts without command_sha256 will fail workflow completion validation; document migration/reverification. Direct legacy validator calls without approved_commands remain compatible.
- Next: regression tests for changed command, missing digest and legacy workflow state; inspect policy sealing and replay protection. Hash binding is not authentication. Tests/CI not yet verified.

## Freshness protocol (mandatory)
Every checkpoint must update the UTC ISO 8601 timestamp above and the last implementation commit. On resumption, fetch this file from the live remote, inspect current branch HEAD, main, newer commits and any competing development branches or PRs. Compare timestamps and commit ancestry; a timestamp alone is not proof of freshness. If this checkpoint is stale, reconcile newer changes and consult their checkpoint or the previous conversation if necessary before editing. If conflicting or unverifiable, report the discrepancy rather than assuming this is the latest state. Never rely on a cached copy alone.

- cce8fbb: added command binding regression tests for changed argv, missing/incorrect digest and legacy direct calls. Execution unverified. Next inspect policy sealing and replay protection, then run CI and document migration.

- 721f495 / 89dc1db: bind visual receipts to task UUID and sealed bundle digest at finish and completion. Reject unmodified receipts from other tasks/bundles; not protection against an attacker able to rewrite hashes. Next verify exact workflow diff, add context regression tests, assess trusted collector boundary, run CI. Older persisted receipts require reverification. No tests run yet.

- 5b6a97a: context binding regression tests added (valid context, changed task, changed bundle, missing digest). Next verify workflow diff and trusted collector boundary, run tests/CI, document and deploy. Tests not executed in this iteration.

- 1cd2e26: docs/verification-trust-model.md documents trust boundary, migration and independent attestation requirements. Reviewed workflow context call sites and governance sealing. Last code commit remains 5b6a97a. Next implement reviewed collector provenance and isolation policy, integrate doc navigation, run CI and verify Pages. No deployment verified.

- e611f9d: optional collector_provenance schema validates exact metric collector coverage, relative canonical paths and SHA-256 syntax. Schema only: runtime file hash, command-to-path binding, symlink rejection and isolation still pending; do not claim provenance enforcement. Next implement runtime checks and tests, then CI and Pages.

- 06cd6d1 / bda4b46: verify declared collector file SHA-256, reject symlink components, require explicit argv token, enforce before/after final checks and completion. Explicit argv membership is not proof of execution; cwd, interpreter, dependencies, races and isolation remain unresolved. Next regression tests, verify command schema/cwd semantics and CI, update docs/navigation and Pages. No tests run.

- ba39e4c: pinned collector must be argv[0] exactly './'+declared path; reviewed runner uses cwd=root and shell=False. Optional provenance now requires direct executable (POSIX-oriented; interpreter-based and Windows portability need explicit design). Shebang/dependencies, resolve_argv semantics, races and isolation still pending. Next add regression tests and run CI; update docs and Pages. No tests run.

- c1cbf73: regression coverage for valid pinned collector, decorative argv, modified/missing file and symlink. Reviewed resolve_argv: resolves provisioning references only; still inspect reference grammar. Next prioritize actual test execution/CI, fix failures, then explicit interpreter profiles and docs/Pages. Tests not run.

- CI observed for checkpoint c2b886a: existing PR; GAICA tests run 49749284468 and Build GAICA documentation run 49749284441 both in_progress. Next fetch conclusions and failed job logs, fix failures before merge. This checkpoint may trigger newer runs; verify exact head SHA. Pages deployment not verified.

- CI for c2b886a verified: Python 3.10 and 3.12 unit/integration jobs SUCCESS, documentation/navigation SUCCESS, documentation build/integrity manifest SUCCESS. Mobile atlas job 153256404777 still in_progress although every reported step succeeded. Next confirm terminal status and current head, integrate trust model into generated navigation, implement remaining profiles/isolation or explicitly scope them, then merge and verify Pages. No merge or deployment yet.

- 05645d9: trust model now documents direct collector profile, verified CI checkpoint and shared cross-domain verification engine scope (UI/UX initial integration; others prospective). Next wire atlas navigation, interpreter profiles and independent runner. Pages not deployed.

## Deferred spin-off TODO — GAICA graphical workflow observability UI
User requested 2026-12-16. Deferred until more development capacity is available; do not interrupt current verification roadmap or start implementation now. Goal: graphical workflow UI showing execution state of any GAICA process, not only verification or UI/UX. Proposed future scope (not yet approved design): workflow graph with dependencies, live node status, execution history, logs, metrics, evidence, approval gates and failure/retry visibility. Prefer a read-only observability layer over a stable domain-neutral workflow event/state interface; evaluate architecture and technology later. No implementation or stack selection yet.

- 225bb08: canonical atlas source quality chapter now includes quantitative verification, trust boundaries and references. Generated HTML/Markdown not regenerated yet; next run canonical generator and commit outputs before CI/Pages. Comparison before change: branch 41 ahead, 0 behind main. Workflow Studio remains deferred.

## Permanent operating rules
Git is the source of truth. A new chat needs only the repository URL and instruction to locate the freshest HANDOFF. Implement rather than merely propose; apply GAICA to its own development. Use modular reusable deterministic components, avoid unnecessary hardcoded or inline logic, preserve compatibility or document migration. Consult the user only for consequential unresolved decisions. 'Sigue' or 'Seguimos' means execute the next pending work, not repeat a status summary. Documentation is part of every deliverable: maintain canonical atlas sources, regenerate derived HTML/Markdown/diagrams with official tools, update references and skill routing, preserve Android/iOS mobile UX, and verify CI and live Pages after integration. Record actual test evidence, never inferred success. Maintain a current prioritized backlog separately from historical audit entries; remove completed items from the current backlog. Preserve other agents' changes and reconcile competing checkpoints before writing. No artificial batch-size limits.

- 5f97526 / 9de7648: synchronized quality Markdown and HTML using exact canonical generator formatting via connector, without running generator. Next run official --check and CI; correct any drift. No deployment verified.

- CI runs 49751198417 and 49751198435 validate e986b0c; generated atlas consistency confirmed by official check. Next verify mobile job completion and PR merge readiness.

- 9b5ada4 / 99e0876 / b523b44 / 1cda72b / 212c7ba: modular pinned interpreter profile, design contract integration, positive and negative regression tests, trust model update. CI pending.

- 969c388 / a8e630e / f8bdbf2 / 24e4207 / 415bb55: reusable architecture-documentation skill, model/acceptance contract AD-01 through AD-10, route triggers, main router and human-handover references. Skill is committed; atlas renderer and automated checks not yet implemented. CI pending for this head.

- 233c925 through 757a7d5: GDE JSON model/validator, renderer/CLI, fixed local assets, example, schema and tests; portable test matrix. User requested A2UI-like deterministic tool rather than agent-generated SVG. Current GDE is a standalone implementation, not yet integrated with live atlas; no current CI evidence. Continue remaining functional roadmap after documentation increment.

- 8db4df2 through 1779b48: cross-volume source links, terminal anchors, reference status, explicit layer layout for 19 chapters, canonical projection and flow ranking, GVE/GDE extensions, full projection/navigation/drift regression test, CI/Pages build integration and README. Preflight found 264 unique component/group names with no duplicates, not equivalent to executing the Python generator. Next verify actual CI and fix; keep prior roadmap and refactor deferred.

- 88677ad through 87342b8: numbered flow connectors, shared palette, mode-preserving breadcrumbs, terminal JS guard, browser acceptance in Chromium/WebKit mobile and desktop, CI/Pages integration. CI evidence at dbc9428 passed all three pipelines. Current browser checks pending; no deployment yet.

- c40d405 through ffbd113: full-text sections in generic JSON model, original chapter prose and relevant component sections, chapter sidebar/mobile drawer, reading mode and GVE/GDE detail, public verifier regeneration fix, content/browser regression tests. User insists on full replacement only after parity and original arrow semantics; staging route remains. Current branch not merged.

- 4be4af9 through 6f12b4b: independent evidence attestation module, CLI, real Ed25519 tests, protected challenge ledger with transactional one-time acceptance, replay/expiry/concurrency tests, OpenSSL 3 CI requirement, trust-model docs and portable verification skill reference. Parallel GDE work stays in PR #7; coordinate main and HANDOFF before merging. User authorized continuing functional roadmap in parallel. No CI evidence for this branch yet.

- 1ff0da6 through 0903bfc: trusted sealed-artifact expectation adapter, strict quantitative coverage and provenance, negative tests, installed/full protocol documentation, real end-to-end signature and ledger test. CI baseline 02440e2 confirmed 125 tests on Python 3.12 including all ten attestation tests, plus Python 3.10 and browser/docs jobs. Current adapter requires externally pinned reviewed bundle and inventory; not live capture. Next check current CI and continue independent runner, avoiding conflicting HANDOFF edits with PR #7.

- Trusted artifact increment: dfe72cf through 12ed6f0. Closed-world file inventory with no Git/agent exclusions, rejection of links and special files, metadata checks, compatible canonical digest, acceptance contract --snapshot mode and unit/native CI tests. Tests pending exact-head execution. PR #7 SVG desktop race fixed at 923b8c7; its earlier docs/unit checks passed but browser run 49789407125 failed, so revalidate without relaxing assertions. Keep GDE staged; reconcile independent HANDOFF records before merging.
