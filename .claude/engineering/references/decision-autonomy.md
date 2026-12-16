# Configurable decision autonomy

Autonomy controls who makes **design decisions**, not whether the agent may execute unapproved work. The strict controller always requires exact human approval of the sealed bundle and dossier. No mode omits research, candidate evidence, automation assessment, ordered slices or verification.

## Choose the policy before initialization

In the installed project's `.claude/engineering/policy.json`, set:

```json
"autonomy": {
  "mode": "critical",
  "overrides": {
    "architecture": "ask",
    "low_risk": "delegate"
  }
}
```

| Mode | Default question strategy |
|---|---|
| `automatic` | Delegate every configurable category; ask only non-delegable decisions. |
| `critical` | Ask non-delegable decisions plus significant architecture, scaffold, scope, constraints, unknowns, behavior contracts, tool selection, selected critical candidates, persistence and medium-risk slices. Delegate routine options, patterns and low-risk changes. Default for new installations. |
| `all` | Ask every recorded decision, including rejected candidate options; group questions rather than interrupting for each row. |

Overrides are explicit per category: `ask` or `delegate`. Query the complete effective table and non-delegable categories:

```bash
python3 .claude/engineering/workflow.py autonomy
```

Unknown keys and attempts to delegate hard categories are errors. No agent may edit the human-owned policy to increase its own autonomy. An existing project without the optional autonomy property retains its previous strict approval behavior. Changing autonomy during an active task invalidates the governance fingerprint: restart and obtain new approval. Review the observed decision ledger before changing the policy for the **next** task.

## Non-delegable categories

Exact executable definitions (operations and verification commands), tool provisioning or proposed external skill installation, high-risk slices, migrations, declared sensitive impacts, missing/unknown impact classification, and applied/evaluated agent security mechanisms always require review. The final sealed approval is always mandatory regardless of category overrides.

Every slice records `impacts`: an array containing any relevant tags from `security`, `privacy`, `credentials`, `data_loss`, `breaking_contract`, `production`, `external_publish`, `cost`, `compliance`, `unknown`. Use an empty array only after establishing that none applies. The generated plan starts with `["unknown"]`, and missing impact declarations escalate rather than automatically delegating. GAICA validates the declared tags and category; it cannot infer all real-world security or business effects from arbitrary code. Human review, sandbox/least privilege and independent tests remain important.

## Planning and interaction

1. Read the effective policy before discovery. Research every candidate, even delegated decisions.
2. Run `plan`; complete the draft with actual choices, contracts, scope, risks, impacts and commands.
3. Run `python3 .claude/engineering/workflow.py review`. It validates the draft, generates `.hms-state/audit/autonomy-review.json` and reports the exact IDs of required human decisions. No approval or source edits are performed.
4. Present only the HUMAN_REVIEW questions as questions by default. Batch related decisions into readable pages; offer alternatives, recommendation, consequences and evidence. Record delegated choices transparently rather than repeatedly asking for routine decisions. If the human changes a candidate disposition after discovery, restart and re-evaluate; if only the unsealed plan changes, recompute the review. Do not treat silence or a recommendation as approval.
5. Run `seal`. The bundle includes the complete decision ledger (including delegated decisions); the dossier adds the effective policy and pages of at most eight explicit questions. Candidate pages identify decision ownership.
6. The human reviews and explicitly acknowledges the exact required decision IDs in `decision.json`: `decision_review_sha256` binds the ledger, and `reviewed_decision_ids` must contain exactly the required IDs. The seal command emits the required IDs **separately** from the blank acknowledgement list. Only an independent reviewer may populate the list and record the ordinary exact task/report/bundle approval. Rejection means change/reseal, not approval of a subset.
7. Execute with `run` only after authorization; the hard gate recomputes the ledger at approval and on execution boundaries. Missing, extra, duplicate or stale acknowledgements block progress.

A delegated choice is an agent proposal allowed without a separate question, **not** preapproval for software installation, execution, publication, data loss or change of permission. The ledger constrains the controller, but is not a cryptographic proof of human identity or a security sandbox. Maintain independent human control of policy and approval files.
