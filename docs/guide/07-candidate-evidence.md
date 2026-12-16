# 07 · Evidence-first architecture decisions (GAICA v0.7+)

**v0.8 extension:** each row also needs the automation assessment described in [guide 08](08-deterministic-apply-and-persistence.md), including the explicit persistence feasibility check when no deterministic tool exists. The examples below show only the evidence/argument fields; complete the automation object too.

Superpowers Brainstorming can help discover intent and compare approaches. GAICA complements that conversational work with a deterministic requirement: **every option must produce an evidence-backed decision before architecture planning is allowed.**

## Two types of evidence

| Mode | Required for every candidate | Controller-verifiable output |
|---|---|---|
| Existing project / rework | Actual initial project file(s), exact text lines where possible, observation, structured argument | File path, inclusive range, original file SHA-256, range SHA-256, file size, line count |
| New project / greenfield | Requirement, constraint or disclosed assumption; causal analysis; trade-off; conclusion | Required independent argument sections, choice, source, action (when needed), catalogue coverage and immutable matrix |
| Non-text artifact in rework | Actual original file and limited observation, preferably supplemented by a related text citation | Whole-file SHA-256, size and explicit binary/empty/non-UTF-8/oversize limitation |

All five dispositions are covered: APPLY, EVALUATE, REJECT, DEFER, NOT_APPLICABLE. The same file can support multiple decisions, but each option needs its own reasoning. The controller rejects an exactly repeated argument.

## Existing project example (illustrative, not measured evidence)

Imagine a Python API where routes directly access persistence. The candidate is Repository Pattern.

```json
{
  "decision": "APPLY",
  "source": "src/api/routes.py and the project's persistence contract",
  "reason": "The route is directly coupled to storage details.",
  "next_action": "Characterize existing behavior and introduce a repository boundary.",
  "argument": {
    "basis": "OBSERVED_PROJECT",
    "premise": "The existing route directly accesses the persistence implementation.",
    "analysis": "A repository interface separates the route from storage details and enables substitution in contract tests.",
    "tradeoff": "A new boundary adds a type and adapter; avoid a generic repository framework.",
    "conclusion": "Apply a small repository boundary without migrating the entire application."
  },
  "evidence": [
    {
      "kind": "lines",
      "path": "src/api/routes.py",
      "start_line": 12,
      "end_line": 28,
      "observation": "The route directly calls the storage implementation."
    }
  ]
}
```

Keep the controller-generated row identity, group, candidate and catalogue reference as well. This example uses a hypothetical path/line range; the harness must inspect the real file. If it does not exist in the initial inventory, the gate rejects the row.

For an excluded candidate such as a browser UI in a CLI-only agent, cite the actual CLI entry point or architecture/requirements file. Explain why the cited structure does not require the option and acknowledge the limits of the search. An absence claim is not automatically proved by one citation.

## Greenfield example (illustrative design reasoning)

Candidate: Microservices.

```json
{
  "decision": "REJECT",
  "source": "User requirement: a single-user local application",
  "reason": "Independent deployment is not required.",
  "next_action": "",
  "argument": {
    "basis": "REQUIREMENT",
    "premise": "The application is intended for a single user on a local machine.",
    "analysis": "Separate services would introduce networking, service discovery and additional deployment units without an identified independent scaling requirement.",
    "tradeoff": "A modular monolith is simpler now while keeping cohesive domain boundaries; it may need extraction if deployment requirements change.",
    "conclusion": "Reject microservices for the initial design; revisit when independent deployment is an actual requirement."
  },
  "evidence": []
}
```

If the local/single-user constraint is an assumption rather than a user-supplied fact, set basis to DESIGN_ASSUMPTION and disclose it. Do not fabricate requirements or claim that design choices have been tested. Source fields should identify the real conversation, specification, local source or verified external material used.

## Execute the evidence gate

```bash
python3 .claude/engineering/workflow.py init --profile "Python"
python3 .claude/engineering/workflow.py status
# Harness updates .hms-state/workflow/evaluation.json after investigation.
python3 .claude/engineering/workflow.py plan
# Inspect .hms-state/audit/candidate-evidence.json
# Draft and seal the plan only after the gate succeeds.
```

The generated ledger contains the complete normalized matrix and a digest. For rework the controller reads the original bytes itself, checks the initial inventory SHA-256 and generates line-span receipts. It ignores supplied receipt values and never duplicates raw source excerpts in the report. The human can inspect the referenced lines, and original file versions should be retained in version control.

The automatically detected mode is rework if substantive inventoried artifacts exist. A brief-only repository can explicitly use `init --mode greenfield`, but implementation files, manifests or other project artifacts block that override. Installer-only bookkeeping is not enough to classify a project as rework. Tracked/eligible file scope depends on Git ignore rules and the reviewed policy; inspect it with the human.

### Invalid evidence examples

- A nonempty reason but no structured argument.
- Quoting the catalogue reference as the only evidence for an existing project.
- A file that was created after initialization, a path outside the project or a symlink.
- A made-up line number, a whole-file reference in place of exact lines for supported text, or an invented hash.
- Copying the same argument across options or leaving placeholders.
- Declaring existing implementation files to be greenfield to avoid file evidence.

`status` exposes per-candidate evidence errors. `plan` will not advance until the entire matrix passes. `seal` recomputes receipts and rejects a modified matrix or baseline, then includes the argument and file citations in the human-reviewed report. The approval hash covers the evidence as part of the task bundle.

## Boundaries and upgrades

File provenance and structural reasoning checks cannot prove semantic relevance, detect all hallucinations, validate the truth of internet citations or distinguish every invented claim from accurate research. A protected human-review/CI process remains essential. The controller never stores source excerpts; the harness must not copy secrets into observations or arguments. Non-text/oversized receipt limitations are explicit.

This release changes the strict evidence schema. Existing v0.6 installations preserve their policies and require a reviewed engine/skill upgrade; restart any in-progress strict task under the new schema with fresh approval. Read-only and legacy approval-only projects remain unaffected until strict workflow is enabled.
