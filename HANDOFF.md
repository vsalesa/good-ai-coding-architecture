# GAICA — Development handoff

Updated (UTC, ISO 8601): 2026-12-17T05:55:14+00:00. Repository: vsalesa/good-ai-coding-architecture.
Active documentation branch: feature/gex-contract-evidence. Main 525d5b1c24d255f2cfaa663c408ed312c86ea9ea (PR #15 merged).
Branch base at checkpoint: 525d5b1c24d255f2cfaa663c408ed312c86ea9ea.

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
0. **Immediate priority: close GEX beginner guide.** PR #14 merged and public verified (GAICA 49984354002, portable 49984353886, Pages 49984353879). PR #15 merged 525d5b1; main GAICA 49985227583, portable 49985227531 and public Pages 49985227466 succeeded. All 20 examples, 158 steps, 17 skills, canonical activation projection, previous/next/index and browser tests in tests/browser/ are published. This final issue #11 increment adds a reusable catalogue of 17 evidence-linked contracts and separate execution/selection classifications across all 158 steps; optional evidence, inputs/outputs/limits and test payload excerpts; blocked-path educational simulation; URL restoration of exact case and step when returning from atlas. Corrected manual start/finish sequencing. 27 focused local unit tests, catalog/projection checks and JS/Python syntax passed. Browser executables unavailable locally; exact-head Chromium/WebKit, full CI and public deployment pending. No new runtime or GUI features. After deployment verify and stop feature development; maintainer beginner acceptance remains manual. GUI and Workflow Studio deferred.

1. Portable collector profile validated on Linux, Windows and macOS, integrated in main.
2. Functional PR #8 merged at a18971a; post-merge GAICA tests 49790167003, portable 49790166544 and public Pages build/deploy/verify 49790166518 all succeeded. Includes independent Ed25519 verification, SQLite single-use challenge ledger and reviewed acceptance contract derivation. Continue independently controlled measurement runner, isolation, signer/key custody, trusted inventory and external mandatory gate. Do not equate signed evidence with independent measurement or local COMPLETE with external acceptance.
3. Complete planning integration, generalize verification across domains and implement progressive removal of human supervision.
4. Update documentation and skills/routing as applicable, validate, integrate into main and verify live GitHub Pages for each stable increment.
5. After functional roadmap, reconcile and resume refactor/repository-architecture (checkpoint c1e4fc9); reorganize Python, tests, configuration, tools, resources, docs, imports and governance checks. Workflow Studio is explicitly out of scope per user instruction (2026-12-16); do not implement it.

## Current limitations
Main ea46fef PR #10 merged and post-merge CI/Pages succeeded; GEX remains on its feature branch until exact-head CI and deployment. Original route unchanged. All new section/component simulations remain hypothetical illustrative scenarios, not actual execution evidence. Card intrusion sampling passed in Chromium; path-path crossing and SVG visual review remain pending. SVG export is viewport/font dependent, no server-side SVG yet; links require hosted atlas access. Generic dense flow fallback remains permitted, canonical audit rejects it. Independent signatures require trusted keys, protected ledger storage and genuine independent measurements; rollback resistance, runner isolation and mandatory acceptance gate are absent. Python flags are not OS sandboxing or dependency attestation.

## Scope freeze — maintainer instruction (2026-12-16)
Finish only previously agreed requirements. Routine implementation, defect fixes, tests, documentation and publication may proceed autonomously. Any scope extension or new functionality requires explicit maintainer approval before implementation; report it separately, do not silently add it to acceptance criteria. Workflow Studio remains excluded. Do not implement a new scope-control subsystem without approval.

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

- b5a3fc9 through bd8efe0: modular deterministic flow geometry, visible edge labels, original directed arrow style and responsive connector gutters, browser assertions. Dense graph label fallback remains; not yet visually reviewed or tested. Staging route unchanged.

- 2e96333 through 7af1254: 92 section examples and 188 canonical component examples, generic optional example field and schema, escaped prose renderer, Markdown, mandatory exact coverage in GAICA adapter, regression tests and skill requirement. Examples generated only on GDE staging route. PR #7 remains open, current CI pending. Parallel PR #8 a63cf2d green; reconcile before merge.

- bacf3c5 through eac1abd: 21 distinct overview scenarios, validated exact related_sections references, Read in context links, escaped Markdown examples and regression/browser coverage. All 188 component and 92 section examples retained. Examples baseline CI green except queued native workflow; current head pending. PR #8 baseline all green; coordinate merge and HANDOFF reconciliation.

- f4cf508 through 57f9db8: standalone SVG exporter from trusted visible DOM geometry, native text/rect/path elements, retained absolute links, fallback transition legend, UI controls, deterministic asset manifest, desktop download and mobile/desktop XML tests, documented limitations. Current head CI pending. Stop changing PR #7 until exact head can be validated and published. PR #8 remains all green at a63cf2d; reconcile parallel checkpoint edits before merge.

## Reconciled functional history (PR #8)
- 4be4af9 through 6f12b4b: independent evidence attestation module, CLI, real Ed25519 tests, protected challenge ledger with transactional one-time acceptance, replay/expiry/concurrency tests, OpenSSL 3 CI requirement, trust-model docs and portable verification skill reference. Parallel GDE work stays in PR #7; coordinate main and HANDOFF before merging. User authorized continuing functional roadmap in parallel. No CI evidence for this branch yet.
- 1ff0da6 through 0903bfc: trusted sealed-artifact expectation adapter, strict quantitative coverage and provenance, negative tests, installed/full protocol documentation, real end-to-end signature and ledger test. CI baseline 02440e2 confirmed 125 tests on Python 3.12 including all ten attestation tests, plus Python 3.10 and browser/docs jobs. Current adapter requires externally pinned reviewed bundle and inventory; not live capture. Next check current CI and continue independent runner, avoiding conflicting HANDOFF edits with PR #7.

- 923b8c7: synchronized SVG export browser assertions with completed hash-based view transition. GAICA/docs passed; portable macOS cancelled. Reconcile main's independent evidence changes without altering the original atlas or replacing the staging route; validate exact resulting merge head.

- f915a39: PR #7 integrated after all exact-head workflows passed (including macOS). User reconfirmed all remaining GAICA roadmaps except Workflow Studio. Bounded label placement expansion and full-chapter desktop/mobile coverage added on feature/gde-label-placement; CI and visual acceptance pending.

- 5c963af: PR #9 integrated after all exact-head checks passed; enrich 92 section examples with concrete files, commands/tools, expected observations and failure cases. Section text remains plain-text JSON and original scenario text retained. Full CI and public verification pending; do not extend scope.

- db10981: section simulation increment; 188 component cases authored in four parallel batches, checked exact ID coverage with no missing/extra/duplicate suffixes, and integrated into existing example JSON. Added regression checks for rendered full simulation text. This does not claim examples were executed or expand runtime scope. CI pending.

- 9599e62: complete example simulation corpus integrated in PR #10. Local visual audit reproduced mobile perspective/history defect and verified minimal tab/anchor scroll + opaque header fix in Chromium with both desktop/mobile viewport. Exact asset match with published baseline confirmed. Browser regression added; all new-head CI pending.

- eee0d5e: CI found desktop Chromium forward-history scroll regression (job 153666410365, line 153). Align recognized fragments after hashchange instead of relying on native position calculated for previously hidden layout; retain same-hash and modifiers semantics. HTTP mirror with enriched GVE examples: Chromium Pixel 7 and 1440x900 passed five runs each before test extension, three runs each after manual-history-restoration regression. No full repo or WebKit tests locally. macOS prior job cancelled. New exact-head CI pending; do not extend scope.

- CI scope separation (user-approved): the current GDE changes are presentation, example content and web tests, not runtime/generator changes. Keep GAICA tests, documentation build, public Pages build/verification unchanged. Portable workflow now runs its scope policy on every PR/push; full Linux/Windows/macOS matrix remains mandatory for any non-allowlisted (including generator, schema, runtime, mixed or unclassifiable) change and on manual/weekly runs. Known web-only or routing-policy files skip the native matrix explicitly and a stable portability-gate validates the classification and matrix result. Policy tests pass locally (4/4); new GitHub workflow and required-check configuration have not yet been verified. Earlier macOS job was cancelled without accessible logs; retry was queued. No claim of macOS success on the release head. No route changes and no Workflow Studio.

## Guided Explorer checkpoint — 2026-12-16
- Active branch: feature/guided-explorer. Last implementation commit at checkpoint: 94acc9de7b30ccb609c542dfcd673c6803a087ba.
- GEX is a beginner-oriented guide: installation, skill usage, practical examples, understandable options and recommendations, progressive technical detail. Initial shared catalog: docs/architecture/source/interaction-use-cases.json (20 cases). Existing detailed scenario: explorer-scenarios.json.
- GUI (GAICA User Interaction) explicitly deferred by maintainer. Preserve renderer-independent semantic interaction data for later reuse; do not implement GUI adapters or runtime integration in GEX scope. Simulated responses never authorize runtime actions.
- Current batch: 20 walkthroughs and recommendation interactions rendered; technical detail links to GDE for responsive settings. 11 focused local tests and both validators passed. Browser executable unavailable in this workspace. PR #12 exact first head fcc96a5: documentation 49980187149 and portable 49980186999 success, GAICA 49980187014 Python 3.10/3.12 and documentation success, Chromium all 20 GEX examples passed; WebKit mobile overflow on technical paths caused mobile-atlas failure. Candidate responsive wrapping fix and improved diagnostic committed; verify new exact head, then merge and verify public Pages. Remaining cases need individual detailed technical scenarios. No new features without approval.

## GEX next increment — 2026-12-17
- First release PR #12 remains the immediate priority: exact head be77ee6ac26e0e9811c4695d106225f9aede1e1d; GAICA tests 49980524042 and documentation 49980524135 succeeded (Chromium/WebKit desktop/mobile), portable 49980524019 awaits macOS. Do not merge until exact-head checks green, then verify public Pages. Do not mix this follow-on branch into PR #12 while that validation runs.
- Follow-on branch feature/gex-technical-cases adds four detailed simulations (first web, fix bug, modularize, resume) on top of responsive settings. Five scenarios validated locally against GDE component IDs; referenced skill SKILL.md files confirmed in repository. Browser regression expanded to all linked scenarios and a skill-file test added; full CI not run yet. Rebase or reconcile after PR #12 merges; open a separate PR then. Remaining issue #11 work: technical coverage for remaining 15 use cases, step navigation and activation map, evidence-linked transition classifications and precise existing contract guarantees. GUI remains deferred; no new runtime capabilities.

## GEX publication and CI scope — 2026-12-17
- PR #12 exact head passed all three workflows and merged at c1c005a. Pages 49982507164 build/deploy success, public verification pending at checkpoint.
- User asked why web-only work waits on macOS. Existing classifier fail-closed on unrecognized GEX files; shared builder and CI workflow changes in first release justified full matrix. Explicitly allowlisted known GEX-only paths in follow-on branch, retained unknown/runtime/shared/CI build paths as full-matrix. Six local routing tests and both catalog validators passed. Verify actual scoped workflow before claiming the native matrix is skipped.

## GEX complete technical case catalog and test organization — 2026-12-17
- PR #13 fully public-verified: GAICA 49983130163, portable 49983130200, Pages 49983130211 all success.
- 20/20 beginner cases now have a scenario_ref and matching technical scenario, validated against canonical GDE components. The 15 new scenarios cover feature changes, planning, verification, scope, autonomy, approval, error recovery, harness migration, publishing and documentation. These are illustrative, not runtime evidence; existing contracts are described at a high level, not claimed as tool-call schemas.
- Test organization: browser implementations live under tests/browser/ (not discovered by unittest, no package marker), legacy tools/test_* scripts delegate via tools/run_browser_test.py; validations and unit tests remain separate. Exact GEX/browser files recognized by CI classifier, mixed/shared/unknown paths still full matrix. Local 22 focused tests, both validators and compilation passed. Open PR and verify exact-head CI, then verify public Pages. Do not equate illustrative cases with executable traces.

## GEX navigation and activation map — 2026-12-17
- PR #14 exact-head all green, merged 44c0b4a. Await public Pages 49984353879 before merging this increment.
- Dedicated tools/build_explorer_activation.py consumes existing canonical GDE build_model without changing it. It derives overview group memberships and per-step active component from actual parent chain. Generated source explorer-activation.json checked against canonical model by unit tests. No runtime claims: non-highlighted means absent from illustrated steps.
- UI shows current step, previous/next and index with current position, textual illustrative transition and block condition, and optional activation map. Every one of 20 scenarios has navigation and map assertions in browser regression. 25 local tests and JS syntax passed; exact-head Chromium/WebKit and public verification not yet run. No new runtime or GUI features.

## GEX contract evidence and return navigation — 2026-12-17
- Evidence links pin the reviewed source revision 525d5b1; validation checks file, symbol and line. If implementation changes, review the educational model and refresh evidence links/lines with the new revision. Shared definitions separate guidance, conditional host integration and external/unverified behavior from implemented contracts. Test payloads are excerpts, not a universal tool-call API. Classification describes rules and uncertainty, not observed live execution.
- URL case/step restoration and the blocked path do not write workflow state or authorize actions. Recovery button returns to the educational walkthrough, not an actual runtime retry. Real GDE diagrams remain navigable; GEX map is an educational projection.
- Local tests: 7 explorer activation/contracts, 4 guided scenarios, 7 portability routing, 9 interaction catalog; JS and browser script compile. Browser CI and public Pages required before closure.

- PR #16 head 4adef13: docs 49987047373 and portability gate 49987047364 passed (native matrix skipped), Python 3.10/3.12 and Chromium GEX passed in GAICA 49987047386; WebKit mobile visibility assertion failed. Follow-up coalesces History API URL updates and isolates history write errors from rendering, flushes before atlas navigation, and asserts selected case/disclosure plus eventual URL in browser regression. Suspected rapid History API write limit; exact WebKit fix still needs CI verification. No merge or deployment at this checkpoint.
