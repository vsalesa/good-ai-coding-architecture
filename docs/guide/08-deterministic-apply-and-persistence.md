# 08 · Deterministic apply, paginated dossiers and progressive externalization (v0.8)

GAICA treats the harness as a researcher and designer, not as the author of repeated infrastructure scripts. Reuse an existing deterministic tool first; capture the missing capability as a proposed reusable artifact only when its boundary and tests are understood. Keep uncertain reasoning with the harness and human review.

## 1. Discovery can grow without skipping the required list

```bash
python3 .claude/engineering/workflow.py init --profile "Python" --profile "AI agents / RAG"
python3 .claude/engineering/workflow.py status
python3 .claude/engineering/workflow.py add-option --group tools --name "Newly discovered tool" --reference "Verified official documentation URL"
```

The example name/reference are placeholders for a genuinely discovered option. Supported groups are tools, skills, scaffolds, patterns and protocols. Registration appends a stable identity; it cannot remove an original candidate, duplicate an existing name, or happen after planning begins.

Every option now has an automation assessment in addition to the v0.7 evidence and argument. Status values:

| Status | Meaning |
|---|---|
| EXISTING | An established deterministic capability has been identified; name it and record why. |
| PARTIAL | Some operations are deterministic; explicitly separate the part that still needs judgement. |
| NONE | No suitable deterministic capability has been established. Assess whether it can be persisted. |
| NOT_APPLICABLE | Automation is irrelevant to the option for a stated reason. Not allowed for a selected tool/scaffold. |

Choose a disposition: REUSE, PERSIST, HARNESS, DEFER or NOT_APPLICABLE. REUSE requires EXISTING/PARTIAL. NONE requires an explicit PERSIST/HARNESS/DEFER choice. This is a feasibility assessment, not proof of determinism or a requirement to build a custom tool for every technology.

Example: a repeated LLM-based normalization task, not yet automated:

```json
{
  "automation": {
    "status": "NONE",
    "existing_tool": "",
    "decision": "PERSIST",
    "reason": "The input and output contracts can be specified, but no evaluated tool covers this operation.",
    "proposal": {
      "artifact_type": "CLI",
      "bounded_task": "Normalize validated records to a stable schema",
      "contract": "Typed input and normalized output, deterministic error codes",
      "fixtures": "Representative valid, malformed and ambiguous records with approved expected outcomes",
      "promotion_criteria": "All agreed fixtures and regression tests pass, failures explicitly handled and outputs reviewed",
      "human_oversight": "Human approves contract, evaluation and release; retain manual fallback until promotion"
    }
  }
}
```

Artifact kinds: CLI, LIBRARY, CODEMOD, GENERATOR, VALIDATOR, WORKFLOW, RULESET, TEST_FIXTURE, RETRIEVAL_INDEX, REUSABLE_SKILL. A reusable skill is not necessarily deterministic. Neither a passing fixture nor a persisted prompt alone certifies autonomy. The progressive-externalization approach is to identify repeatable boundaries, capture reliable examples, test and version an artifact, and reduce oversight only after independent evidence and human approval. A PERSIST selection is only a hypothesis; it does not automatically implement a tool or allow bypassing review.

## 2. Configure actual tooling before sealing

The human reviews package source, version, license, security, dependencies, scripts and exact commands. Define project-local operations and checks in policy.json. Preview without installing:

```bash
python3 .claude/engineering/workflow.py tools
```

If research discovers a new tool after init, the human can edit only `operations` and `commands` and run:

```bash
python3 .claude/engineering/workflow.py configure-tools
```

This refreshes the pinned configuration and before measurement while retaining the original inventory and research. Other policy/engine/configuration changes require a restart. No tool is installed here; the human approves the exact sealed dossier before APPLY.

### Reusable provisioning recipes

Example policy excerpt (versions illustrative, verify suitability and provenance before selecting):

```json
{
  "operations": [
    {
      "id": "cookiecutter",
      "kind": "pip-install",
      "package": "cookiecutter",
      "version": "2.6.0",
      "index_url": "https://pypi.org/simple",
      "timeout": 180
    },
    {
      "id": "web-scaffolder",
      "kind": "npm-install",
      "package": "create-vite",
      "version": "6.0.0",
      "registry": "https://registry.npmjs.org",
      "timeout": 180
    }
  ],
  "commands": [
    {
      "id": "cookiecutter-version",
      "argv": ["@gaica-python:cookiecutter", "-m", "cookiecutter", "--version"],
      "timeout": 30
    }
  ]
}
```

Merge with the existing policy; do not blindly approve this example. Actual tools must be appropriate and pinned. Each recipe gets a deterministic project-local location under `.hms-state/tools/` based on its complete definition. The controller creates a local venv for pip, installs only wheels from the reviewed index, or runs npm with `--prefix`, `--save-exact`, `--ignore-scripts`, no audit/fund prompts. No global installation is needed. A version pin fixes the requested package, not all transitive dependencies; prefer reviewed hash-locked requirements/lockfile-based commands and isolated CI environments for stronger reproducibility.

For a downloadable release artifact, define `kind: "https-download"`, `url` (reviewed HTTPS release URL without credentials), `filename` (safe basename), `sha256` (actual verified 64-digit lowercase SHA-256), `timeout`, optional `max_bytes` and optional `executable: true`. The controller streams to a temporary file within a managed directory, verifies the digest and size, then atomically places the artifact. It refuses mismatched hashes, does not automatically unpack or execute downloaded code, and rechecks the digest before subsequent local workflow execution. Identical verified bytes may be reused from cache.

Any existing supported CLI or scaffolder can also be represented as an approved `{"id": "...", "argv": [...], "timeout": ...}` operation. Use verified command arguments, not generated shell scripts. For other package managers, pin versions/commit/artifact integrity in the reviewed argv and keep installation isolated. A generic command is not sandboxed and may have external side effects; use least privileges.

### Symbolic tool paths

- `@gaica-python:cookiecutter`: local venv interpreter for that pip recipe.
- `@gaica-tool:web-scaffolder`: local managed directory.
- `@gaica-tool:release/tool.bin`: path inside a managed download directory.

These are individual argv values, not shell interpolation. The controller resolves them from the approved recipe, rejects escaping paths and verifies that tool provisioning comes before consumers in the plan. Use `workflow.py tools` to see destinations and recipe previews. OS-specific binaries and checks (especially npm launchers) must be verified for the target environment.

## 3. Generate the plan and paginated review dossier

```bash
python3 .claude/engineering/workflow.py plan
# Fill the generated .hms-state/audit/plan.json with real design, scope and contracts.
python3 .claude/engineering/workflow.py seal
```

The controller generates the plan draft automatically from the installed template and selected candidate decisions, leaving choices requiring actual evidence blank. It also generates `.hms-state/audit/automation-backlog.json` and candidate evidence receipts. No custom scripts, Markdown, diagrams or hash computation by the harness are needed.

The output directory `.claude/engineering/workflow/tasks/<task-id>/` contains:

- `report.md` — executive summary, disposition chart, coverage counts and links.
- `pages/001-architecture.md` and subsequent pages — diagrams, baseline, research, choices, tooling, implementation and behavior contracts.
- Automation backlog and candidate research directory — links to detailed option pages, grouped by family.
- Candidate pages — at most eight options per page, each with its decision, source, argument, file evidence and automation/persistence assessment together, plus contents/previous/next navigation.
- `bundle.json` — sealed structured decisions, plan, governance and the exact SHA-256 manifest of *every* page.

Read the index in a Markdown viewer or on GitHub (commit the reviewed dossier as a unit). This is a paginated Markdown dossier, not a physical PDF. The bundle hash binds every page; modifying, deleting or inserting a page invalidates approval. No option is summarized away from detailed review.

## 4. APPLY uses approved recipes and existing tools

The plan must have a dedicated `method: "provision"` slice before any consuming operation. Its `paths` is an empty array: no inventoried application files may change. It lists the relevant tool ID, behavior contract, `operation_ids` for the reviewed recipes, and at least one approved `check_ids` checking the installed capability. The rest of the required plan fields (title, dependencies, risk, verification, rollback, etc.) still apply.

For example, the following are partial slice fields, not complete plans:

```json
{
  "id": "P1",
  "method": "provision",
  "paths": [],
  "operation_ids": ["cookiecutter"],
  "check_ids": ["cookiecutter-version"]
}
```

A later generator slice depends on P1 and calls the reviewed scaffolder command using `@gaica-python:cookiecutter` or another approved tool reference in its argv. Generation paths must match the reviewed application scope.

Once the human approves the task bundle and full linked report:

```bash
python3 .claude/engineering/workflow.py run
```

The controller starts and executes the next nonmanual slice, checks receipts/scope and runs approved verification, then proceeds in order. It stops before a manual slice (returns MANUAL_REQUIRED), a failed check, unsafe scope or an exhausted retry budget. For a manual slice, explicitly start, edit as approved, verify, then resume `run`. Existing `start/apply/verify/finish` commands remain available.

## Limits

Local receipts and hooks do not sandbox arbitrary command execution; protect policy, engine and approvals independently. Pin package sources and dependencies, review network permissions and use least privilege. Downloads are content-hash checked; package versions are exact direct pins but installs can have transitive dependency/platform variation. Tool caches live in ignored/provisioned state; a clean CI runner must reconstruct any required tool environment through reviewed CI bootstrap/caches. Package-manager invocations and download responses are tested using controlled fixtures, not a live internet install in the author's environment. Real tool compatibility needs project-specific verification.

Current strict tasks need a reviewed restart on upgrade to the new matrix/dossier schema; existing policies remain human-controlled. Legacy approval-only mode remains unchanged.
