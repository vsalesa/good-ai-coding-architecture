# Deterministic apply and progressive persistence

Use the project-local controller instead of generating management scripts. For every candidate record `automation`: status EXISTING/PARTIAL/NONE/NOT_APPLICABLE, existing_tool (required for EXISTING/PARTIAL), disposition REUSE/PERSIST/HARNESS/DEFER/NOT_APPLICABLE, reason and proposal. A selected tool/scaffold cannot avoid assessment; NONE requires an explicit persistence feasibility decision. PERSIST requires artifact_type (CLI, LIBRARY, CODEMOD, GENERATOR, VALIDATOR, WORKFLOW, RULESET, TEST_FIXTURE, RETRIEVAL_INDEX or REUSABLE_SKILL), bounded_task, contract, fixtures, promotion_criteria and human_oversight. This is a proposed capability, not a guarantee of reliability. Preserve oversight until demonstrated and approved.

Register newly discovered options with `workflow.py add-option --group tools --name "Name" --reference "Verified source"` before planning. Never remove the required base catalogue. `plan` generates the draft, evidence receipts and persistence backlog; fill only real project-specific data. `seal` renders a navigable report with at most eight candidates per page and SHA-256 manifest covering every page. Review all pages before approval.

Review tool definitions in policy.json. `workflow.py tools` previews operations without execution. To incorporate human-reviewed commands/operations discovered after init, use `configure-tools` before seal; other governance changes require restart. Use provisioning recipes rather than ad hoc install scripts:

- pip-install: id, package, exact version, HTTPS index_url, timeout; local venv, binary wheels only, noninteractive.
- npm-install: id, package, exact version, HTTPS registry, timeout; project-local prefix, ignore lifecycle scripts.
- https-download: id, HTTPS url, filename, verified sha256, timeout, optional max_bytes/executable. Atomic placement only after hash checks; never auto-execute.
- command: id, argv, timeout; reviewed existing CLI invocation, no shell interpolation.

For managed tools use an individual argv value `@gaica-python:<pip-id>` or `@gaica-tool:<recipe-id>/relative-path` (or directory alone). A recipe produces a stable project-local destination under .hms-state/tools. Define dedicated `method: provision` slices with empty application paths, approved recipe operation_ids and executable verification checks before consuming tools. Run `workflow.py run` only after human approval; it executes approved nonmanual slices in order, validates, stops at manual work/failure, and finishes when all checks pass. Use manual exceptions only with a documented reason. Direct version pins do not lock all transitive dependencies. Use reviewed lockfiles, least privilege and independent CI. See repo guide 08 for complete examples.
