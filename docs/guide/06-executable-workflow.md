# 06 · Executable workflow and mandatory candidate review

GAICA 0.6 introduced a persistent controller to the existing routed skills. The controller is deterministic; the researcher is not. It does not choose an architecture, search the internet, judge a paper, install skills or prove that a citation is true. It ensures that every required catalogue entry is accounted for, that decisions and the plan are sealed before edits, and that operations/checks follow the approved sequence.

![Workflow gates and responsibilities](diagrams/executable-workflow.png)

## Responsibility split

| Agent / harness (research and judgement) | GAICA controller (enforcement) | Human reviewer |
|---|---|---|
| Inspect current code, characterize behavior, identify intended stack and risks | Capture inventory; union detected/explicit profiles; generate stable candidate identities | Confirm scope, intended stack, policy and commands |
| Search specialist skills, scaffolds, frameworks, patterns, reference projects and current documentation | Require one disposition, source and reason per candidate, no omissions or duplicates | Review relevance, credibility, trade-offs and installations |
| Propose architecture, visual changes and ordered slices | Validate plan schema, path scopes, command IDs and prerequisites; seal report and evidence | Approve exact task, bundle and report hashes |
| Run deterministic tools first; make manual exceptions explicit; repair failures | Check active slice; execute approved argv; record receipts; require final gate | Review bounded failures, replan if needed, protect governance and CI |

## 1. Configure the project

Install the kit, enable the compatible hooks where supported, and configure stack-native commands in `.claude/engineering/policy.json` **before** initialization, or refresh human-reviewed command/operation definitions before sealing using `workflow.py configure-tools` (v0.8). The human reviews all commands, dependencies, executable/template provenance and side effects. Keep commands deterministic and noninteractive where possible; use argument arrays, not shell interpolation. For example, an existing Python project with pytest and Ruff installed:

```json
{
  "require_workflow": true,
  "commands": [
    {"id": "test", "argv": ["python3", "-m", "pytest", "-q"], "timeout": 120},
    {"id": "lint", "argv": ["ruff", "check", "."], "timeout": 60}
  ],
  "operations": [
    {"id": "format", "argv": ["ruff", "format", "src/"], "timeout": 60}
  ]
}
```

Merge these fields into the installed policy; do not replace the other safeguards. The snippets are examples, not a prescription to install these tools. Verification commands must not change inventoried project files. Generator outputs must fit the approved scope. A non-tool policy change after initialization requires a new discovery/approval cycle. Tool definitions alone can be refreshed before sealing using configure-tools; no installation occurs during research.

## 2. Deterministic discovery queue

From the target root:

```bash
python3 .claude/engineering/workflow.py init --profile "Python" --profile "AI agents / RAG"
python3 .claude/engineering/workflow.py status
```

For existing projects, detected profiles are always included. For greenfield/ZIP projects, explicitly declare the intended profiles (see `toolbox.json`); detection alone cannot infer all stacks or future project types. Confirm them with the human. The queue includes cross-stack architecture, GoF design, data/API, quality, discovery and scaffold options; detected/selected stacks add native patterns, tools and scaffolds. Agent profiles add **every individual candidate** across the 16 agent research families, including RAG, orchestration, MAST, UI, protocols and evaluation. The catalogue is a baseline, not a claim that every tool in existence is covered. Register newly discovered alternatives with `workflow.py add-option` before planning. They receive the same evidence and automation review; changing the base catalogue requires reviewed reinitialization.

The controller creates `.hms-state/workflow/evaluation.json`. The harness reads the candidates and performs research using available search and approved specialist skills (including Superpowers where installed). Each item has a stable ID, group, candidate and catalogue reference. Complete decision, source, reason, next_action, structured argument and evidence fields.

**GAICA v0.7 requires a hard evidence gate for every candidate**, including REJECT, DEFER and NOT_APPLICABLE. Rework requires real file anchors from the initial project inventory, precise line ranges for text and a structured argument; greenfield requires a structured rationale with an explicit premise/basis, analysis, trade-off and conclusion. Existing implementation files cannot opt out by declaring greenfield. See [07 · Mandatory candidate evidence](07-candidate-evidence.md) for complete valid/invalid examples.

The v0.8 automation assessment is also mandatory: assess existing deterministic capabilities, partial automation, or a proposed progressively persisted capability with contract and evaluation. See [08 · Deterministic apply and persistence](08-deterministic-apply-and-persistence.md). Choices are APPLY, EVALUATE, REJECT, DEFER and NOT_APPLICABLE. APPLY and EVALUATE require a next action. Use EVALUATE for a proposed experiment with its criteria; do not imply that it has been run. Applicable external claims need verified, identifiable sources and release/version evidence as available. Mark uncertainty honestly; do not invent URLs, research or test results.

```bash
python3 .claude/engineering/workflow.py plan
```

If any candidate is missing, duplicated, renamed, undecided, lacks evidence/justification or needs an action, the transition is refused. No percentage threshold or optional research array can bypass this. Use `status` for remaining candidates and validation errors. The exact evaluated matrix and controller-generated evidence receipts are frozen for the planning phase. Inspect `.hms-state/audit/candidate-evidence.json`. A changed baseline or changed evaluation invalidates sealing.

## 3. Plan, report and human approval

Only after the matrix passes, complete the automatically generated `.hms-state/audit/plan.json`, including actual discovery evidence, architecture diagrams, alternatives, approved method, contracts, path scopes, risks and rollback. For each change, add `check_ids` and `operation_ids`, referring to the reviewed policy definitions. A manual change can use an empty operation list; any generator/codemod/migration/formatter/contract generation/tool check requires actual approved operations.

Example slice fields (merge with the complete template):

```json
{
  "id": "C1",
  "method": "formatter",
  "paths": ["src/"],
  "operation_ids": ["format"],
  "check_ids": ["lint", "test"]
}
```

Paths are exact relative file names or directory prefixes ending in `/`; no glob, root wildcard or parent traversal. The plan order is mandatory; dependencies may refer only to earlier slices. Run:

```bash
python3 .claude/engineering/workflow.py seal
```

The controller emits the exact human decision fields and writes a versionable task bundle and visual Markdown report under `.claude/engineering/workflow/tasks/<task-id>/`. The dossier is paginated: report.md is a navigable executive index with links to thematic pages and the candidate directory; at most eight options per candidate page. It includes all structured arguments, initial evidence receipts, automation assessment and coverage. The bundle manifest pins every page by hash. The **human**, not the harness, changes `decision.json` to match the reviewed architecture, scaffold, mode, task ID, bundle SHA-256 and report SHA-256, with actual reviewer identity. The controller cannot self-approve. Altering the sealed bundle, report or pinned engine/policies invalidates approval.

## 4. Execute and verify

```bash
python3 .claude/engineering/workflow.py start C1
python3 .claude/engineering/workflow.py apply C1     # if approved operation_ids exist
python3 .claude/engineering/workflow.py verify C1
python3 .claude/engineering/workflow.py status
# Repeat start/apply/verify for subsequent slices in order.
python3 .claude/engineering/workflow.py finish
python3 .claude/engineering/quality.py check
```

After approval, v0.8 `workflow.py run` executes nonmanual slices sequentially and stops at manual work. Dedicated provision slices install or download reviewed tools in local managed storage. See guide 08. The controller runs commands via Python subprocess with reviewed argv, timeout and captured result; it refuses out-of-order steps, missing operations, scope violations, unsuccessful checks and validation-induced file changes. It records file inventory and command receipts per slice. Failures do not advance the state; correct within the approved scope and bounded retry budget. Partial failed generator output must be restored before retrying. If a final gate fails after every slice passed, or the needed fix changes approved scope/tools/architecture, preserve evidence and ask the human to approve a replan. Use `init --restart` only after review; it issues a new task ID and does not inherit approval. Existing task bundles remain available.

For a new model or compacted conversation, start with `status`, not memory. Commit the tracked task state, sealed bundle, report and decision for the independent CI gate. Do not commit credentials, private research or sensitive command logs: review/redact the configured command outputs before running them, and protect the repository appropriately. The draft matrix lives in ignored local state, but sealed decisions and receipts are versionable.

## 5. Enforcement boundaries

- Fresh installations enable `require_workflow`. Earlier installs preserve human-owned policy: review/merge updated engine, skills and templates, then explicitly enable it.
- Native hooks and the portable bridge can deny supported direct edit requests. Unrecognized patch schemas fail closed. Shell/API tools can have arbitrary side effects; post-tool/final inventory is a detective control, not a sandbox. Ignored paths, external systems and transient changes are outside its proof.
- Research completeness is structural, not epistemic: generated receipts verify baseline bytes and line ranges, not whether the agent interpreted those lines correctly. Structured arguments do not prove external searches, relevance or factual accuracy. Human review and independently designed tests are essential.
- Receipts are local evidence, not tamper-proof attestations. Protect the controller, policy, approvals, checks and CI with independent repository permissions/review; enforce required CI before merge. A runner that can rewrite the gate is not an independent trust boundary.
- A read-only session can pause without finishing. Do not claim a partially executed plan is complete. Native live-model compliance depends on host callback support; the tests exercise simulated payloads and actual local subprocess checks.

## Test the controller without a model

From a GAICA clone:

```bash
python3 -m unittest discover -s tests -p test_workflow.py -v
```

The disposable integration fixtures demonstrate catalogue omission/duplicate denial, scope violations, approval tampering, retry, ordered operations/checks, final gate and restart. No external model or credentials are required.
