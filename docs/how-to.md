# How-to: use GAICA on a real software project

> **GAICA v0.6:** for fresh installations, follow the [strict executable workflow](guide/06-executable-workflow.md) for mandatory candidate decisions, sealed approvals and ordered slices. Standalone approval/report examples below describe the legacy approval-only gate; research and architecture guidance still applies.

Start at the [README](../README.md) to choose an installation method. This guide is about the project workflow after installation. Keep your kit checkout outside the target project.

## 1. Install and review

Use the npx or Python installer against your target, with the appropriate `--harness`. Start with `--dry-run`; inspect the proposed files and source before enabling hooks or CI. The target receives local skills, governance files and instructions. Inspect `.claude/engineering/` (this path is shared by all profiles).

Optional: add `--enable-hooks` for Claude or Codex, then verify registration and trust in your actual host. Other agents have independent checks and a documented JSON callback bridge. For CI, request `--github-ci`, configure dependency setup and make the gate a required status check in the hosting platform. The installer cannot configure remote protection rules.

## 2. Establish the initial state

From the target root:

```bash
python3 .claude/engineering/quality.py audit
python3 .claude/engineering/quality.py check
```

Expect AUDIT for the first command and BLOCKED for the second until the human records a real approval. The check returns nonzero for BLOCKED, FAIL and VALIDATOR_ERROR; AUDIT and PASS return zero. Preserve existing dirty Git changes and run an original smoke test for existing applications.

## 3. Request an architecture decision

Give the agent the actual problem and constraints. For example:

> Use GAICA. Before implementation, compare at least three sensible scaffold/architecture combinations for a Python web app with a small REST API and localized UI. Show proposed folders, source links, dependency footprint, test strategy, risks and expected handover. Do not write application source until I choose.

The agent should load the router, discovery, selection and scaffolding skills; inspect official tool/template sources and propose a choice rather than execute a generator immediately. You may choose a native minimal scaffold, a richer existing template, retain an existing structure, or a justified manual option. Prefer the least complex design that meets the requirements.

## 4. Configure, report, approve architecture and configure quality

Use `python3 .claude/engineering/configure.py --root .` to collect local stack and tooling hints. The agent follows skill-discovery to search installed and external skills, recommend needed installs, and refine architecture with approved Superpowers skills. Then follow deterministic-tooling and preimplementation-planning. Generate the visual report as described in the [report guide](../.claude/engineering/references/preimplementation-report.md). Review it before any product writes.

When you have selected an actual option, create an ADR using `.claude/engineering/templates/architecture-decision.md` (for example `docs/adr/0001-architecture.md` in your project). Record the same decision in `.claude/engineering/decision.json`. This is an illustrative record only:

```json
{
  "status": "approved",
  "mode": "greenfield",
  "architecture": "modular monolith with application/domain/infrastructure boundaries",
  "scaffold": "uv init (version verified during discovery)",
  "approved_by": "your reviewer name",
  "approval_reference": "docs/adr/0001-architecture.md",
  "report_path": "docs/gaica-preimplementation.md",
  "report_sha256": "REPLACE_WITH_EXACT_SHA256_OF_REVIEWED_REPORT"
}
```

The default new-install policy also checks the report marker, safe relative path and exact SHA-256. All three fields, `architecture`, `scaffold`, and `approved_by`, must be nonempty strings for the starter gate. The human approves and edits this file; don't copy the sample as an automatic approval or treat it as cryptographic proof of identity. The ADR should also describe versioned scaffold choices, configuration, dependency boundaries, trade-offs and actual acceptance criteria.

Next review `.claude/engineering/policy.json`. The shipped policy has `commands: []`. Add your chosen, installed stack commands before implementation. For a Python application that has Ruff and pytest installed, the relevant policy fields might be:

```json
{
  "commands": [
    {"id": "lint", "argv": ["ruff", "check", "."], "timeout": 120},
    {"id": "tests", "argv": ["python3", "-m", "pytest", "-q"], "timeout": 120}
  ],
  "python_forbidden_imports": [
    {"from": "src/myapp/domain/**", "import": "myapp.infrastructure*"}
  ]
}
```

Merge these fields into the existing policy rather than replacing it. The paths, commands and module names are examples; inspect the actual project and configure suitable tools. The gate runs reviewed argv arrays without using a shell. Missing executables fail the gate. Native framework-specific checks (e.g. ESLint localization/style rules, ArchUnit, import-linter) should be configured and tested on positive and negative fixtures; see the [enforcement guide](../.claude/engineering/references/enforcement.md).

For existing code, review the AUDIT report's `findings` and `counts`. If historical debt must temporarily remain, **a human** can record only approved blocking fingerprints and their allowed counts in `baseline.json` (a fingerprint-to-count object). Never baseline Python syntax failures or add new allowances simply to make a run pass. Reduce debt allowances as fixes land.

## 5. Implement in small slices

Ask the agent to execute only the approved design, starting with the smallest meaningful slice. It should use the existing framework conventions, keep responsibilities separated, keep UI copy/styles/configuration in appropriate resources, preserve contracts, and avoid unnecessary patterns. Ask it to record persistent task state using the supplied template. For existing code, establish characterization tests before moving behaviour.

Run independent validators, tests, and build at each slice. If the gate fails, fix the root cause, not the rule or baseline. If the agent cannot resolve the failure inside its configured rework budget, demand a BLOCKED handover with outstanding evidence. For a new session, read the ADR and task-state file and inspect the persisted gate result; revalidate rather than trusting old summaries.

## 6. Handover and acceptance

Ask for a final report with the actual tree, changed files, architecture and scaffold rationale, configuration and resource locations, how to build/test/run, verification evidence and known limitations. Use `.claude/engineering/templates/handover.md`.

Verify independently:

```bash
python3 .claude/engineering/quality.py check
```

Confirm stack tests and build were configured and actually ran. Review the Git diff, especially governance and test changes. Set independent CI requirements; no local agent hook can prove that a person or shell never bypassed it.

## Troubleshooting

| Symptom | Action |
|---|---|
| Initial BLOCKED | Record a real human decision after discovery, not an automatic approval. |
| Skills not found | Explicitly ask the agent to read the installed router; inspect the selected [profile](harnesses.md). |
| Hook not registered | Verify the host version, trust and hook settings using the [native smoke procedure](native-smoke-test.md). Don't bypass trust. |
| Installer refuses conflicting files | Compare versions and manually merge; preserve the human-owned policy, decision and debt baseline. |
| New hardcoded text still slips through | Check extension coverage and configure stack-native AST/translation tooling. The starter gate only checks selected HTML literals. |
| A validator command is missing | Install reviewed project dependencies or correct the approved command; never treat an execution failure as a pass. |
| User changed the policy | Revalidate; discuss changes explicitly and update the decision/ADR as required. |
