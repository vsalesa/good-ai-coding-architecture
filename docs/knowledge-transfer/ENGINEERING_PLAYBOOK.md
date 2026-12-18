# Engineering playbook — inherited operating protocol
Owner: Victor. Standing engineering practice, 2026-12-18. Applies beyond GAICA unless explicitly overridden. This operational consolidation elaborates existing principles; it does not authorize new runtime features or gates.

## 1. Decision protocol
Before material changes: identify actual problem, evidence, constraints, existing capabilities, simplest viable option, alternatives, relevant principle/pattern, benefit, cost/risk, maintenance and verification. Challenge assumptions from both owner and agent. Distinguish fact, hypothesis and proposal. Justify decisions to reuse, defer, remove or simplify as well as implement. No forced pattern or verbose ADR for routine edits. Ask before scope expansion; execute already approved fixes without repeated permission.

## 2. DRY and native-first protocol
1. Search repository for equivalent behavior, contracts, schemas, utilities and tests.
2. Inspect actual harness capabilities, permissions and established external tools/frameworks.
3. Reuse directly when semantics and guarantees match; adapt at the boundary when necessary.
4. Extract shared logic only when responsibility and invariants genuinely coincide. Do not merge coincidentally similar code.
5. Keep authoritative state/schema/config in one place; derive views and summaries. No parallel controller, duplicate ledger or duplicated validation without independent security justification.
6. Verify equivalence, regressions and fallback. Document why reuse or new code was selected.
Example: derive status --summary from canonical status, not a second progress database. Use actual native task tools where available, not a new task scheduler.

## 3. KISS / YAGNI / SOLID protocol
Start with the smallest solution satisfying observed requirements and guarantees. Reject speculative abstractions, generalized engines and adapters without a demonstrated use case. Separate cohesive responsibilities, prefer composition, invert dependencies at real boundaries, preserve substitutability and small interfaces. Avoid inline monoliths, hardcoded environment values, circular dependencies and unnecessary layers. Use framework conventions and established scaffolding. Choose MVC, MVVM, layered, hexagonal/clean or vertical slice based on actual needs, not dogma. Defer complexity with explicit trigger for reconsideration.

## 4. Deterministic-first protocol
Classify operations by whether inputs, contracts and effects can be validated deterministically. Prefer existing deterministic tools for eligible operations; use model judgment for discovery and decisions that require it. Validate structured inputs/outputs and semantic constraints; controller owns enums, schemas and evidence. Provide internal contract-first prompts, granular diagnostics and bounded repair. Never invent missing evidence or weaken approval to repair invalid JSON. Preserve host permissions, explicit fallback and independent human approval. Uncertain external effects stop for inspection; do not blindly retry or claim exactly-once. Measure actual benefit, not theoretical determinism.

## 5. Increment execution protocol
At start: read latest HANDOFF.md, inspect branch/PR/issue and exact remote head/CI, reconcile newer owner decisions, identify next approved task, coordinate one writer per branch. Confirm existing vs greenfield classification with human intervention when applicable.
During: reproduce observed defect, choose coherent increment, implement maximum safe scope, parallelize independent tasks where available, preserve contracts and acceptance gates. Run focused regression then relevant integration/full checks; avoid identical reruns without reason. Do not add features merely because discovered along the way. Record proposed extensions separately for owner approval.
At end: inspect diff, verify tests, commit and push when authorized, inspect exact-head CI, update handoff with timestamp and evidence. If CI pending, label pending. Continue next approved increment while execution capacity exists. 'Sigue' means execute, not narrate. No arbitrary ten-change cap for GAICA.

## 6. Handoff update protocol
Update the existing authoritative HANDOFF.md after each material verified increment and before stopping, changing agent or branch. Do not replace historical evidence indiscriminately. Keep current checkpoint easy to find, timestamp UTC ISO 8601. Include:
- Active branch, PR/issue, scope and priority.
- Exact implementation SHA and current remote head (distinguish documentation-only revisions).
- Completed changes and affected files/modules.
- Decision / principle / reason / alternatives / trade-off.
- Test commands, environment, counts, results; CI run IDs and exact tested SHA.
- Known limitations, failures, blockers and pending approvals.
- Next executable task and acceptance criteria.
- Explicit deferrals and scope changes with owner authorization.
Never mark authored tests as passed, previous green CI as current, simulated hook fixtures as real Claude acceptance, or commit as deployed. If unable to write handoff, disclose and provide checkpoint text for recovery.

## 7. Definition of done and release
A change is implemented when actual code exists; verified when relevant tests/evidence pass; accepted when agreed gates and human approvals are met; released/deployed only with actual release/deployment evidence. Keep these states distinct. Verify exact-head CI, supported platforms, installation/update and real harness behavior where required. Documentation and examples reflect actual contracts, files and deterministic/non-deterministic transitions. Separate web and runtime delivery where practical. Do not broaden acceptance to claim universal enforcement or token savings without measurements.

## 8. Communication and autonomy
Be critical and constructive, not automatically agreeable. Use concise progress grounded in actions and evidence. Explain material engineering trade-offs and limitations. Ask only for genuine human decisions; do not repeatedly request continuation. If blocked, identify specific blocker, attempted alternatives and next actionable step. Never claim background execution without actual running mechanism. Maintain current handoff and durable memory separately; update compact only for material decisions.

## 9. GAICA-specific application
Current P0 stabilization supersedes advanced GDC expansion. Reconcile live backlog before editing. A/B baseline closure is bounded, not universal. Reuse controller and native capabilities; no speculative orchestration. GCR mandatory context and explicit fallback preserved; QMD optional; no unmeasured token claims. GDE/GEX/Pages must explain actual flows and evidence. Preserve independent approval. Archive test artifacts in batches of 100 where applicable, keeping latest 100 and working links; verify existing archive policy. Telemetry on demand only, designated private destination and owner authorization. On December 23, 2026 prepare reverse handover with new decisions, exact heads, tests, blockers and next action.
