# P3.11 baseline: GAICA-001 (counts/timestamps/paths only; no private content)
Root R = /home/claude/gaica-validation/runs ; folders: D=20261218T070108Z-discovery-895f87, S1=20261218T073740Z-seal-1cd7f6,
S2=20261218T073847Z-seal-4043cb, C=20261218T080727Z-complete-2cf577. H = <folder>/artifacts/.hms-state
Exporter (/home/claude/gaica-validation/gaica_export.py) writes per capture: manifest.json (captured_utc, gaica_ref_declared, stage, file sha256/bytes,
command exit codes), workflow-status/gcr-stats/gdc-report/selection-report .json (CLI outputs), claude-version.txt, and 5 .hms-state JSONs
(workflow/evaluation, audit/plan, candidate-evidence, automation-backlog, autonomy-review). Never raw transcripts. seal/ and quality-check*.json come from extra manual copies (not exporter-written).
"GAICA-001" appears only in the git commit message of the validation repo (8c1bae3c, 2026-12-18T09:07:37+01:00 = 08:07:37Z), not in data files.
Run: task id 368546f8..., mode rework, Claude Code 2.1.352 (claude-version.txt), gaica_ref 391fb058... (S1 manifest says "unknown").

## 1. Wall-clock time
FACT (only 4 UTC timestamps exist: <folder>/manifest.json -> captured_utc):
- D 07:01:08.765  (workflow-status.json phase=PLANNING)
- S1 07:37:40.200 (phase=APPROVAL, blocked "Exact sealed workflow and report require human approval")
- S2 07:38:47.281 (phase=APPROVAL, same; first capture with seal/ dir)
- C 08:07:27.459  (phase=COMPLETE, completed=[C1])
Intervals between captures: D->S1 36m31.4s; S1->S2 1m07.1s; S2->C 28m40.2s; D->C total 66m18.7s.
FACT: earliest recorded activity = gcr-stats.json latest.timestamp 2026-12-18T06:40:40.769Z (identical in all 4 captures; the only GCR call).
  06:40:40 -> D capture = 20m28s; 06:40:40 -> C = 86m47s (lower bound of run duration, only if that GCR call was the run's first action; INFERENCE).
INFERENCE: capture intervals are NOT phase durations. Approx mapping: PLANNING (up to D) is partially measured; PLANNING->APPROVAL ~36.5m (includes agent finishing plan + review + seal);
  APPROVAL wait (human) is not separable: S2 at 07:38:47 is the last pre-approval snapshot, C is after approval+EXECUTING+VALIDATION, 28.7m combined.
NOT RECORDED: start time of DISCOVERY, any phase-transition timestamp, approval timestamp, per-phase EXECUTING/VALIDATION duration, human wait time.
  Verified: no workflow-status field, evaluation.json, plan.json, seal/bundle.json, or receipt contains a timestamp (grep for time/date/_at/utc/elapsed found only manifest.captured_utc, gcr timestamp/elapsed_ms).
  /home/claude/p0/.claude/engineering/workflow*.py has no datetime/timestamp writes (grep) so the controller does not persist them.

## 2. Tokens / cost
NOT RECORDED. No token, cost, model-id, usage or transcript field in any exported file (exporter deliberately excludes transcripts). Only model-adjacent datum: claude-version.txt = Claude Code 2.1.352 (no model name).
Needed: per-session usage from Claude Code (transcript usage blocks or OTel/`/cost` output) summed per phase with phase boundaries (see section 9).

## 3. Discovery rows (H/workflow/evaluation.json == H/audit/candidate-evidence.json .evaluation; both 42; identical in D,S1,S2,C — evaluation.json sha256 0709499106a8... in all 4 manifests)
FACT: 42 rows. By decision: NOT_APPLICABLE 26, APPLY 9, EVALUATE 4, REJECT 2, DEFER 1.
By group: design 9, architecture 8, data_contracts 6, discovery 6, cross_stack/scaffolds 6, quality 4, cross_stack/tools 3.
Automation field (rows[].automation.status): NOT_APPLICABLE 28, NONE 12, EXISTING 2. All rows source = one single string (one discovery pass).
Plan-level options (plan.json .options, 11): NOT_APPLICABLE 5, APPLY 2, REJECT 2, DEFER 1, EVALUATE 1. skill_discovery: status SEARCHED, 4 queries, 6 candidates; patterns 5; superpowers 1.
FACT: discovery table unchanged between D and C (same hash) -> no rework of discovery after planning.

## 4. Evidence citations
FACT (candidate-evidence.json .evaluation[].evidence): 42 citations, exactly 1 per row, all kind=lines, each 1 line long (end_line-start_line+1 = 1);
distinct cited files: 1 (a single path under graphify-out/, same for all 42). Each has receipt {file_sha256,size_bytes,line_count,span_sha256}.
INFERENCE: evidence is thin (one 1-line span of one generated file backs every row); useful as a "citation_count / distinct_files" regression metric.
Plan-level: plan.json contains 22 `evidence` fields (strings) across options/current/target/skill candidates.

## 5. Human questions / HUMAN_REVIEW
FACT (S2/seal/bundle.json .decision_review; also H/audit/autonomy-review.json in S1,S2,C): 80 decisions: HUMAN_REVIEW 28, AGENT_DELEGATED 52; required_ids = 28; config.mode = critical; final_sealed_approval_required = true.
HUMAN_REVIEW by category: architecture 12, critical_candidate 4, contract 4, tool_selection 2, scaffold 1, scope 1, constraints 1, unknowns 1, unknown_impact 1, execution_definition 1.
Seal dossier: S2/seal/bundle.json .dossier: 21 pages, page_size 8; decision-question pages = 4 (pages/008-011) ; report.md 60 lines; Status PROPOSED.
Interaction (selection-report.json): attempts/returns/without_terminal_event: D 1/0/1; S1 2/1/1; S2 2/1/1; C 2/2/0. failures 0 always.
INFERENCE: selection calls = human-selection tool calls (AskUserQuestion-like) -> 2 observed total, both returned only by C; "a return does not prove a human selected" (file notice). So 28 required decisions were resolved via 2 selection calls (or another channel) - not determinable.
NOT RECORDED: separate seal ledger files. S1/S2 contain no ledger/approval record; no record of the actual approval event, who/when, or answers given (only counts).

## 6. Plan / tests / quality
FACT (H/audit/plan.json in C; D version was smaller 5665 B vs 13376 B): changes (slices) = 1 (id C1, risk low, 3 paths, method manual, 1 check_id "test", 0 depends_on); contracts = 4 (B1-B4, each with test); targets 2; tools 2; unknowns 1; constraints 5.
workflow-status C: completed ["C1"], phase COMPLETE, next "complete".
FACT (C/quality-check.json, quality-exit-code.txt = 0): status PASS, findings [], blocking [], commands: test exit_code 0; output "Ran 19 tests ... OK" in 0.081s (unittest discover -s tests -v).
FACT: C/artifacts/tests/test_expenses.py: 19 `def test_` (matches run) -> tests run 19, passed 19, failed 0.
Code size (C/artifacts): expenses.py 37 lines, expense_summary.py 28, tests/test_expenses.py 113 = 178 lines. Note: plan C1 lists 3 paths; both source files + test exist.
Executing/validation time not separable (see 1).

## 7. Controller CLI invocations / tool calls
PARTIAL. FACT: gdc-report.json observed_attempts (hook classifications, all UNCLASSIFIED:CONTINUE): D 60, S1 87, S2 87, C 103. Deltas: 60 (start..D), +27 (D..S1), +0 (S1..S2), +16 (S2..C).
Per file notice: "Observed hook classifications only, not tool execution, complete coverage or authorization."
INFERENCE: GDC attempts ~ pre-tool-use hook events ~ agent tool calls (upper-bound proxy of 103 calls total incl. Bash/Edit/Read). Execution+validation phase used only 16 hooked calls (S2..C) vs 87 before approval.
NOT RECORDED: count of workflow.py CLI invocations, per-subcommand counts (status/review/seal/approve/...), exit codes of those, durations.
(manifest.json .commands records only the exporter's own 5 report commands, all exit_code 0.)

## 8. GDC / GCR (P3.12 / P3.13)
FACT GDC: only counts above; every classification = UNCLASSIFIED:CONTINUE (0 classified ALLOW/BLOCK/other) -> GDC classification is effectively inactive/unclassified in this run. 
FACT GCR (gcr-stats.json, identical in all 4): status observed, recorded_context_calls 1, engine fts5-bm25 x1, retrieval_status insufficient x1, index_status fresh, required 11, selected 6, omitted 4, mean/elapsed 11 ms, retention_limit 1000. Evidence note: "Local CLI results, not proof the agent consumed them".
INFERENCE: 6 selected + 4 omitted = 10 != required 11 (1 unaccounted; check meaning of fields). GCR used once, early (06:40:40), never again during planning/execution; retrieval "insufficient".
selection_probe: see section 5.

## 9. Missing metrics and smallest proposed changes (PROPOSAL ONLY)
1. Phase timestamps: in workflow.py state transitions append {phase, utc} to state (e.g. `phase_log` list) and print in `status --json`; exporter then captures it for free (workflow-status.json). Also record approval event utc + approver channel.
2. DISCOVERY start: log utc at `workflow.py start/begin` (task creation) in same phase_log.
3. Tokens/cost: exporter option `--usage` that reads Claude Code session transcript (~/.claude/projects/*/*.jsonl) locally and exports ONLY aggregated sums (input/output/cache tokens, model id, message count, first/last ts) per time window; no text. Alternative: enable OTel metrics (claude_code.token.usage, cost.usage) to local file. Per-phase split requires item 1.
4. CLI/tool call counts: add `gdc.py --report` fields: first/last timestamp and per-tool counts; and have workflow.py append one line per invocation (subcommand, exit, ms) to .hms-state/telemetry.jsonl; export it (counts only).
5. Human-question ledger: persist each decision_review answer (id, choice, utc) to a ledger file under .hms-state and include in export; today only counts of required_ids exist.
6. Exporter hygiene: always pass --gaica-ref (S1 = "unknown"), add run id (GAICA-001) to manifest, export seal/ and quality-check.json automatically (currently only present via manual extras), record stage consistently.
7. GCR stats: add per-phase call counts and timestamp list (currently only `latest`); clarify required vs selected+omitted.
8. Compute script for later runs: derive sections 3-6 mechanically from the JSONs (counts above reproducible with ~20 lines of python over H/audit files).

## Caveats
- S1 and S2 are two seals 67 s apart with identical evaluation/plan/autonomy hashes; S1 has no seal/ dir, so a re-seal likely happened (INFERENCE: ref fix from "unknown").
- All intervals are capture-to-capture, not controller-measured.
