# GAICA — Development handoff

Updated (UTC, ISO 8601): 2026-12-17T12:45:57.769Z. Repository: vsalesa/good-ai-coding-architecture.
Active development: GCR Lite hybrid increment on feature/gcr-lite, explicitly authorized by maintainer. Stable GAICA/GEX release remains closed; other features remain deferred.
Last GCR implementation checkpoint: cea87e2da1e9a59460a631f456e1a2aca8b296e8; quickstart 4c05ce517dca747787ce874f94af20387a7bce58.

## Active GCR checkpoint (supersedes historical freeze only for GCR)
- Main/base was 2b4c07b7d3ad9cc1df2500df4988aac9dd97ddb4; implementation draft PR #22. PR #20 belongs to separate documentation work; do not combine.
- Modules: gcr_routes, gcr_index (FTS5 BM25), gcr_retrieval, gcr_qmd, gcr_fusion (RRF), gcr_context, gcr CLI. Installed Claude/Codex/OpenCode regression tests cover dry-run, reindex and mandatory context.
- CI at 29c9ecb4b0f291c81eefc6632af6d3c182ee357f: Python 3.10 and 3.12 passed (169 tests on 3.12); documentation build and portability passed; mobile-atlas failed on hardcoded GEX evidence revision, corrected at 744fcac4f4fa6557540d79767326bb351bc907be.
- Implementation 2ab0cbf4fba2d7326775cece8f9ce5fd0973a8e4: exact unique verified file/heading routing before BM25; ambiguous/stale hits consult QMD when enabled. Opt-in --enable-qmd on installer and reindex; project-local named QMD index with independent config/cache, update/embed, fallback on errors, automatic refresh while enabled. No global collection mutation. Four focused local unit tests passed (context, exact routing, managed QMD mocked subprocess isolation and failure); new installed-profile fallback regression awaits CI. Actual QMD executable/models are unavailable in this environment; no claim of live semantic compatibility or measured savings.
- Benchmark: tools/benchmark_gcr.py and gcr-benchmark-cases.json. Local connector-sourced corpus (19 Markdown documents, 75 sections, 13 curated cases); lexical and no-QMD cascade hit@5 13/13, document MRR 0.769; optional-context inclusion 6/13 at 2500 UTF-8 byte budget. Mean optional bytes 1790 lexical / 1583 cascade; not real LLM token measurements. This exposes budget-related omission of relevant sections; improve canonical paragraph/chunk handling and rerun. No live QMD cases executed.
- CI at 2fc4e31e2e8692c97036d2125d281d69b4872b12: GAICA tests 50049614590, documentation 50049614651 and portability 50049614466 all passed. New implementation 0d4263481aac6234699e531ea8ce733006dc7307: preserve complete canonical paragraphs/fenced blocks, query-term selection, shared budget, section SHA and UTF-8 byte offsets, unchanged full mandatory skills. Markdown heading in code fence no longer splits section. Local 10 focused tests passed (7 context, 1 exact, 2 managed QMD). Local repeat benchmark: 19 docs, 74 sections, 13 cases, hit@5 13/13, MRR 0.763, optional expected inclusion 11/13 (was 6/13), mean optional bytes 1856 lexical / 1718 cascade. No semantic backend or actual LLM token measurements. Subsequent freshness implementation supersedes manual recovery. Full CI pending for this head.
- Freshness cea87e2da1e9a59460a631f456e1a2aca8b296e8: FTS metadata records version and canonical path/hash fingerprint; context auto-creates or rebuilds on legacy schema, change, add or delete. A corrupt optional database is preserved with index_unavailable and mandatory skills still returned. Managed QMD readiness is tied to canonical corpus hash; if corpus changes, fall back to FTS until explicit reindex (no model downloads in automatic lexical recovery). 13 focused local tests passed, including real subprocess CLI recovery and mocked QMD stale rejection. Full CI pending.
- Live QMD CI: dedicated gcr-live-qmd.yml runs pinned @tobilu/qmd 2.9.0, Node 22, real installed indexing and embedding, canonical QMD result mapping, real hybrid CLI, and benchmark artifact. First live run 50055584640 installed actual QMD 2.9.0 successfully, but reindex returned unavailable. Added bounded command/stage diagnostics to expose root cause on next run, with regression test passing locally. Second live run 50055871675 identified QMD config normalization between update and embed. Fixed managed config restoration after each trusted invocation; local regression reproduced and passes, including tamper refusal. Re-run live workflow. Keep draft until actual results or report external blocker.
- Pending: exact-head CI, real QMD end-to-end execution with actual embeddings/retrieval, benchmark and calibrated BM25 sufficiency for non-exact cases, trusted workflow/harness activation, then release. Keep required routes and approval gates. Documentation/atlas/GEX integration follows functional release separately.
- INC #21 (cards), INC #23 (Gitflow) and JEV/DCR remain deferred; no scope expansion.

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

## Current status (authoritative; historical entries below are audit history)
**Stable release closed.** GEX issue #11 implementation completed in PRs #12–#16. Final implementation 36af015a761c3268c34d8997b9991efb3176f2b7; exact PR head 7c8d8c272f608adb6849c9c429a8dd5e6ad7a78f passed GAICA 49987607334, documentation 49987606608 and portability gate 49987606634. Main post-merge GAICA 49987969567, portability 49987969558 and live Pages build/deploy/verify 49987969578 all succeeded. Public GEX: https://vsalesa.github.io/good-ai-coding-architecture/architecture/gex/
- 20 examples, 158 steps, 17 skills, 17 reusable contracts with real evidence, classifications, failure simulation, atlas navigation and return to exact case/step. Test implementations remain in tests/browser/. No runtime changes in this increment.
- **No active implementation backlog for the stable GAICA/GEX release.** GCR is the separately authorized increment described above. Maintainer will try the stable release. Manual beginner usability acceptance/feedback remains with the maintainer, not a development blocker.
- Only fix defects in the agreed stable release. New ideas and prior unfinished roadmap items are deferred and recorded in issue #17; create or update an issue without implementing them. Do not autonomously resume roadmap, GUI, Workflow Studio, refactor or other improvements. Explicit maintainer approval is required to start a new phase.
- Automated follow-ups may check release health and existing bugs, but must not start new features or interpret deferred issues as active work. Historical next steps are audit history, not instructions to continue.

## Current limitations
GEX #16 merged and publicly verified; original atlas route unchanged. All new section/component simulations remain hypothetical illustrative scenarios, not actual execution evidence. Card intrusion sampling passed in Chromium; path-path crossing and SVG visual review remain pending. SVG export is viewport/font dependent, no server-side SVG yet; links require hosted atlas access. Generic dense flow fallback remains permitted, canonical audit rejects it. Independent signatures require trusted keys, protected ledger storage and genuine independent measurements; rollback resistance, runner isolation and mandatory acceptance gate are absent. Python flags are not OS sandboxing or dependency attestation.

## Scope freeze — maintainer instruction (2026-12-16)
Maintainer renewed scope freeze on 2026-12-17: close the stable release and stop open-ended development. Only routine defect fixes in agreed scope, tests, documentation and publication may proceed autonomously. Record new ideas in issue #17 or a dedicated backlog issue; no implementation, PR, new acceptance criterion or continuation of historical roadmap without explicit maintainer approval. Workflow Studio remains excluded.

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

## Stable release closure — 2026-12-17
- PR #16 merged 36af015a761c3268c34d8997b9991efb3176f2b7; local Chromium/WebKit and Python CI, public Pages verification, and portable gate all green. Closed implementation scope; future ideas tracked in #17. This documentation-only handoff checkpoint does not change published GEX behavior.
