# GAICA JSON: duplicated data and what could become a reference (analysis only, nothing implemented)

Head analysed: 2788438 (fix/gaica-testing-enforcement). Sandbox: greenfield Python, light task, 5 facets answered "no", 54 rows, plan written with `fill`. Bytes are compact JSON. Tokens not measured.
Rule proposed (Victor 2026-12-20): **reference by default; a full copy only where a sealed approval, a hash or a restore point needs it, each exception listed and justified.**

## 1. Stored JSON (per task, excluding restore points and rendered pages)
| File | Bytes | Duplicate of |
|---|---|---|
| evaluation.json | 27.8 KB | working file |
| candidate-evidence.json | 27.8 KB | identical copy of evaluation (+ sha) |
| bundle.json `evaluation` | 27.8 KB | identical copy (sealed) |
| autonomy-review.json | 24.3 KB | 54 of its decisions (20.3 KB) restate evaluation rows |
| bundle.json `decision_review` | 24.4 KB | identical to autonomy-review |
| state.json `initial_governance` / bundle `governance` | 14.7 KB x2 | identical |
| state.json `catalogue` / bundle `catalogue` | 6.2 KB x2 | identical; its queue is also the id/group/candidate/reference of every evaluation row |
| plan.json / bundle `plan` | 3.0 / 4.1 KB | same plan; `options` (1.7 KB) restates evaluation rows |
Total about 191 KB, about 105 KB (55%) is a second copy of something. Inside one row: `automation` block is identical in 54/54 rows (8.5 KB = 31% of evaluation); id/group/candidate/reference = 6.0 KB (22%), all controller-owned.
Restore points: 3 points = about 680 KB on disk (full file copies each time).

## 2. Communication JSON (GAICA -> LLM), same sample
init 6.8 KB (facet_questions 2.0, commands 1.7, mode_confirmation 1.1, speaking 0.6, native_planning 0.6) | plan 4.1 KB (plan_contract 2.9: testing 1.15, plan_lines 0.6, instructions 0.5) | review 2.3 KB | seal 2.3 KB. Plus the plan draft the LLM must read/edit: 3.0 KB (4.2 indented).
Duplicates: `plan_contract` field lists (case_fields, framework_fields, skill_candidate_fields) repeat the blank rows already in the draft; the contract is also available by reference (`contract`); `options` restates evaluation rows.
LLM -> GAICA: mostly lines via `fill` (about 0.9 KB for the whole plan). The exceptions that still force hand-edited JSON: tools, design contract, testing N/A (no line format for them in `workflow_plan_lines.SPEC`).

## 3. The four blocks Victor asked about
| Block | Written by | Duplicated / derivable | Proposal |
|---|---|---|---|
| tools | controller builds rows from APPLY/EVALUATE `/tools` evaluation rows (name, source, decision, reason copied); LLM adds version, operation | When no tool row was selected the draft has a blank T1, and `validate` ("considered tools before manual") forces the LLM to invent a tool row | Row = `{row: <evaluation id>}`, name/source/decision/reason derived on read; add `tool|id|version|operation` line; accept "stdlib only" without an invented row when every `/tools` evaluation row is decided |
| scaffolds | LLM free text `scaffold` (and `architecture`) in the `plan` line; `options` copied by controller | Text restates the chosen evaluated scaffold row | Default `scaffold` = name of the APPLY scaffold row, or "none (light task)"; LLM writes it only to override; `options` becomes a list of row ids expanded when rendered |
| design contract | LLM, only when a frontend design-system row exists: candidate_id + 11 text fields + exceptions + 5 categories to check ids (373 B blank) | candidate_id = the single APPLY design-system row; token_source/typography/spacing/colors come from the selected system's own reference; verification_checks default when one approved check | Derive/prefill before validation (same pattern as plan_derive) and add a `design` line. NOT run in the sandbox (needs a frontend profile): untested estimate |
| testing N/A | LLM, JSON keyed by a contract id it must guess (`{"B1": {}}` in the draft) | Only core kinds (nominal/negative/boundary) not covered by a case need a reason; the controller can compute those pairs after the cases are filled | `query remaining` lists the missing pairs; line `na|B1|boundary|reason`; the 242 B instruction goes away |

## 4. Where references are safe, and the exceptions (copy kept)
Safe to reference: working copies (candidate-evidence, bundle `evaluation`, `catalogue`, `governance`) once a **content-addressed store** (`.hms-state/objects/<sha256>`) exists, so a hash is both the reference and recoverable.
Exceptions (copy stays, with reason):
1. bundle `plan` + `decision_review`: exactly what the human approved; approval hash binds it.
2. state `initial_governance` and `initial_policy` (14.7 KB, 0.8 KB): drift check compares old against new bytes; bundle copy can be a sha.
3. restore points: full copies by design (undo must not depend on files that changed); candidate to move to git refs, already agreed direction.
4. rendered report pages: derived views whose hashes are in the dossier.

## 5. Risks
- Changing bundle layout changes `bundle_sha256`: apply only to new tasks (bundle format version); tasks mid-flight keep the old layout.
- A broken reference becomes a new block type: needs a doctor exit and a test (Victor's rule: no dead-end blocks).
- Derive-on-read views must render byte-identically to what was approved.
- Hooks and doctor that read these files must resolve references.
Estimated saving here: about 76 KB (40%) keeping the exception copies; about 105 KB (55%) if decision_review/plan also become sha references. LLM side: roughly 1.5-2 KB less per plan call (inline contract by reference, options as ids), not measured with a model.

## 6. Defect found on the way (not fixed)
`plan_derive` writes `check_id` into the blank placeholder test case during `review`; a later `fill` case line no longer sees it as blank (`workflow_plan_lines._blank`) and appends, leaving an empty case row that should fail validation (not verified in isolation). Happens when `review` runs before `fill`, common after failed reviews. Fix: `_blank` ignores `check_id`.

## 7. Model chosen by Victor (2026-12-20): working JSONs carry references; the full contract lives in one place
- **Full contract** = one canonical document, `contract.json`: every evaluated row in full, the expanded plan (tools, options, scaffold, design contract, testing incl. N/A) and the decision review. It exists once per version. Before sealing it is assembled by the controller from the working files (evaluation.json stays the single source of the rows); at seal it is written once, immutable, into the content-addressed store.
- **Working JSONs** (plan draft, autonomy-review, candidate-evidence, bundle, state, decision.json) keep only what is theirs (the LLM's judgment, the human's choices, phase) plus references: row ids and `contract_sha256`. Names/sources/reasons are expanded on read, never stored a second time.
- **Sealing**: the approval hash binds `contract_sha256` (hash of the canonical bytes of the full contract) and the human choices. `approved_bundle()` re-hashes the stored contract and compares; one hash replaces today's chain (evaluation_sha256, bundle_sha256, review sha, governance copies). Nothing referenced by a sealed contract may change; `amend` produces a new contract with a new sha, the old one stays in the store.
- **Restore points**: store the working JSONs plus the list of referenced shas, not file copies of the big files. Restoring checks every referenced sha exists and matches; the contract of the restored point is the one by sha, so working files and contract cannot disagree. Disk: restore points stop copying 27.8 KB evaluation x3 per point.
- **Risks specific to this model**: (1) a derived view must expand byte-identically to what was approved (test: expand(contract) == approved report); (2) a missing/modified object in the store is a new block type and needs a doctor exit; (3) tasks already sealed keep the old layout (contract format version) so existing approvals stay valid; (4) the store must be covered by governance/hook write protection like the bundle today.
