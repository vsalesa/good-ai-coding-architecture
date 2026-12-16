# Mandatory candidate evidence

Every catalogue decision requires a specific, structured argument. Rework additionally requires at least one anchor to a real file in the frozen initial project inventory. No dispositions are exempt, even NOT_APPLICABLE. Research judgement stays with the harness; the controller generates and validates evidence receipts independently.

## Mode

Run `python3 .claude/engineering/workflow.py init --profile "Python"`. The controller defaults to rework when substantive inventoried files exist; installer bookkeeping (.gitignore, .gitattributes, .gitkeep) alone does not count. A brief-only repository may explicitly declare `--mode greenfield` for approved root README, license, notice, requirements, spec and brief names (or docs/brief.md, docs/requirements.md, docs/spec.md). Any other inventoried artifact blocks that override. The structured plan mode must match. Mode and file inventory are pinned before research.

## Write the generated matrix

Preserve identity/group/candidate/reference. Every row must have a decision, source, reason and an argument with these fields:

- `basis`: OBSERVED_PROJECT, REQUIREMENT, DESIGN_ASSUMPTION or CONSTRAINT. OBSERVED_PROJECT is invalid in greenfield.
- `premise`: concrete observation, user requirement, constraint or labeled assumption.
- `analysis`: how this candidate addresses or conflicts with the premise.
- `tradeoff`: alternative, incremental complexity, costs, risks or limitations.
- `conclusion`: explain why the disposition follows. Exact copied arguments across rows are rejected.
- APPLY and EVALUATE also require `next_action`.

Rework requires an `evidence` array with at least one anchor, including for rejected/deferred/inapplicable options. A text example, using a hypothetical project path:

```json
{
  "kind": "lines",
  "path": "src/api/routes.py",
  "start_line": 12,
  "end_line": 28,
  "observation": "The route accesses persistence directly; explain the actual observed coupling."
}
```

Use actual paths and inclusive, 1-based line ranges of at most 100 lines. The controller checks relative paths, the baseline file's existence, actual bytes/hash and range. It computes a file SHA-256 and exact span SHA-256 itself. Do not supply invented receipts. For an empty, binary, non-UTF-8 or larger-than-4-MiB artifact, `kind: "file"` with path and observation is allowed; the generated receipt explicitly limits what it proves. Symlinks, escaping paths, excluded files, governance and new files are not valid baseline anchors. Use text files when possible. A file's mere existence does not prove a candidate is relevant.

Greenfield's `evidence` may be empty; its argument must still distinguish requirements and assumptions, explain the design reasoning, alternatives and conclusion. Do not cite hypothetical implementation files as existing facts. External sources and release/version evidence are still necessary for claims about technologies. For negative claims cite the nearest relevant real file(s), explain the search scope and any uncertainty rather than inventing evidence of absence.

## Gate

`workflow.py plan` rejects missing/inapplicable/malformed arguments, missing anchors, invented or out-of-range file references and copied arguments. On success it generates `.hms-state/audit/candidate-evidence.json` and freezes the normalized matrix. `seal` independently recaptures and compares the matrix and baseline, then embeds receipts and arguments in the sealed task bundle/report. Later approved edits may change the original files: historical receipts remain bound to the initial inventory. Reviewers should inspect referenced baseline lines at review time; original contents are not duplicated into the ledger.

This is verification of provenance and structural coverage, not truth of an observation, semantic relevance, external-source authenticity or adequacy of the argument. Protect governance independently. Existing v0.6 active tasks require human-reviewed restart on upgrade to the new evidence schema.
