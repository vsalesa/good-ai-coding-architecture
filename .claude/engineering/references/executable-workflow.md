# Executable workflow (strict policy)

The agent researches; the controller validates completeness and execution order. With `require_workflow: true`, configure human-reviewed policy `commands` and `operations` (ID, argv, timeout), then use the project-local Python 3.10+ commands:

1. `workflow.py init --profile "Python"` (add intended profiles, e.g. `--profile "AI agents / RAG"`; detected profiles are always retained). Read the generated `.hms-state/workflow/evaluation.json`. Research every entry; keep its identity, record APPLY/EVALUATE/REJECT/DEFER/NOT_APPLICABLE, source, reason and next action for APPLY/EVALUATE.
2. `workflow.py plan` validates exact candidate coverage and freezes research. Use `status` for validation errors. No application edits before approval.
3. Populate `.hms-state/audit/plan.json` using the structured plan template. Include diagrams, actual discovery evidence, contracts, path scopes (exact file or directory ending in /), executable `check_ids` from policy and `operation_ids` for every nonmanual slice.
4. `workflow.py seal` emits the fields for a human to approve in decision.json: exact task ID, bundle hash, report hash/path, architecture, scaffold and mode. Never self-approve. The task bundle includes the mandatory candidate decisions, baseline, plan and pinned governance.
5. `workflow.py start C1`, `workflow.py apply C1` (if operation IDs exist), `workflow.py verify C1`; repeat in order. Repair failures only within approved scope and retry limits; a scope/architecture/policy change needs human-approved replanning. `workflow.py finish` runs the final independent gate.
6. Resume with `workflow.py status`. A new task or human-reviewed `init --restart` requires fresh approval. Persist reviewed workflow state and sealed artifacts for CI. Do not record secrets in research or command output.

Each command above runs as `python3 .claude/engineering/<command>`. For detailed examples and diagrams see the repository's `docs/guide/06-executable-workflow.md`. This is a structural completeness check, not a truth verifier. Local shell/API tools can bypass hooks; protect governance independently and use required CI. Existing installations must review/merge the upgrade; their policy is intentionally preserved.
