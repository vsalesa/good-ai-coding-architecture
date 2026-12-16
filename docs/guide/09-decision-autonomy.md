# 09 · Configurable decision autonomy

[Architecture view](../architecture/approval.md#autonomy) · [Implementation reference](../../.claude/engineering/references/decision-autonomy.md)

GAICA separates who selects an option from who authorizes implementation. Keep the same exhaustive research matrix in all modes; only change who is asked for an explicit design decision.

| Example decision | automatic | critical | all |
|---|---|---|---|
| Reject MVC for a command-line utility | Delegate | Delegate | Ask |
| Choose architecture/scaffold | Delegate | Ask | Ask |
| Select a modest internal refactor | Delegate | Delegate | Ask |
| Medium-risk slice | Delegate | Ask | Ask |
| Migration, high risk or sensitive impact | Ask | Ask | Ask |
| Install a new tool/skill or approve command definition | Ask | Ask | Ask |
| Authorize exact sealed implementation | Human | Human | Human |

The example assumes default category rules without overrides. A project can specify stricter or more permissive ownership for configurable categories. Non-delegable categories cannot be overridden.

## Example session

From the target project configure `policy.json` with `"autonomy": {"mode": "critical", "overrides": {"architecture": "ask"}}` before `init`. Inspect the effective decisions:

```bash
python3 .claude/engineering/workflow.py autonomy
python3 .claude/engineering/workflow.py init --profile Python
# Complete candidate evaluation, then:
python3 .claude/engineering/workflow.py plan
# Complete the generated structured plan, including impacts and checks:
python3 .claude/engineering/workflow.py review
python3 .claude/engineering/workflow.py seal
# Human reviews the questions, delegated proposals and final plan.
# Human explicitly populates the exact decision acknowledgement and approval.
python3 .claude/engineering/workflow.py run
```

## After the task

Review the sealed `decision_review` object in `bundle.json` and the dossier's decision policy and question pages. Compare the decisions which were delegated with actual implementation outcomes and verification evidence. If delegation caused poor choices, set a category to `ask` for future tasks; if repeated successes establish confidence, consider lowering oversight of configurable categories. GAICA does not promote autonomy automatically. Changing mode or overrides after startup requires restarting and obtaining a new approval.

The controller enforces completeness and exact acknowledgements. A host must actually present the questions to its user; this is not a generic interactive UI or proof of human identity. Always preserve separate approval and actual operating-system/host permissions.
