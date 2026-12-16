# 09 · Sealing, manifest and human approval

Authorization refers to the exact sealed task, bundle, index and governance. The integrity checks make changes visible; they are not a cryptographic signature proving the reviewer identity.

[Architecture atlas](README.md) · [Interactive HTML](approval.html) · [Standalone SVG](diagrams/approval.svg) · [Graphviz DOT](diagrams/approval.dot)

![09 · Sealing, manifest and human approval block diagram](diagrams/approval.svg)

**Clickable diagram:** open the HTML file from a downloaded repository in a browser, or use the static web deployment. GitHub Markdown image previews do not preserve embedded SVG hyperlink interaction. These equivalent text links work on GitHub:

- [Validated plan](planning.md) — frozen evidence digest
- [seal()](approval.md#seal) — create bundle and report
- [bundle.json](state.md) — task / governance / manifest
- [report.md + pages](planning.md#dossier) — SHA-256 per page
- [Independent reviewer](approval.md#human) — review design + commands
- [decision.json](approval.md#human) — exact identifiers & hashes
- [approved_bundle()](approval.md#validate) — check all bindings
- [Next permitted slice](execution.md) — only after valid approval
- [Reject / change](recovery.md) — replan + new review
- [Decision autonomy](approval.md#autonomy) — required choice ledger

<a id="seal"></a>
## Seal produces an immutable-by-contract dossier

seal requires PLANNING, validates the plan against policy and the fixed evidence digest, then writes a task directory under .claude/engineering/workflow/tasks/<task-id>/. The bundle contains mode, catalogue, evaluation, plan, baseline, initial inventory, governance hashes and dossier manifest. The index is report.md; linked page files are hashed in the manifest.


<a id="human"></a>
## Independent human decision

Review every relevant page and the approved command arrays. The human records the exact returned approval fields in .claude/engineering/decision.json: status, mode, architecture, scaffold, approved_by, workflow_task_id, workflow_sha256, report_path and report_sha256. The harness should not approve its own plan. Use a protected human review process for real assurance.


<a id="validate"></a>
## Approval checked at every boundary

approved_bundle compares task, bundle hash, report hash, architecture/scaffold/mode, governance and all dossier pages with the decision and state. Tampered, missing or additional dossier pages or changed governance block the task. Revalidation occurs before operations and after external command execution. Rejected/changed scope must be replanned and approved anew.


<a id="limits"></a>
## Trust and threat model

Hashes protect the expected content against unnoticed mismatch inside the controller; anyone with write privileges over controller, decision and repository could attempt to bypass it. Use Git protection, independent CI, restricted credentials and a separate reviewer. Never use GAICA as a filesystem sandbox or as proof of signer identity.


<a id="autonomy"></a>
## Configurable decision autonomy

Choose automatic, critical (default) or all in the human-owned policy before init. Automatic delegates configurable decisions but never the final approval; critical asks significant architecture, scaffold, scope, contracts, tools and medium-risk decisions; all asks every recorded choice. Overrides may select ask or delegate for configurable categories. A human must still review executable definitions, external installations, migrations, high-risk and sensitive or unknown impact changes, and selected security mechanisms.

Run workflow.py autonomy to inspect the effective policy. After completing the plan run workflow.py review to generate the decision ledger and required question IDs. The ledger contains each candidate and plan decision with its owner and rationale. Seal recomputes the ledger, creates paginated review questions and binds it into the sealed bundle. The reviewer must acknowledge the exact required IDs and ledger digest; missing, extra or stale acknowledgements block execution. The user can review delegated choices after the task and adjust the policy for a future task. No mode authenticates the reviewer or automatically proves that all real-world impacts were identified.

## Implementation and further reading

- [.claude/engineering/workflow.py](../../.claude/engineering/workflow.py)
- [.claude/engineering/dossier_report.py](../../.claude/engineering/dossier_report.py)
- [.claude/engineering/decision.json](../../.claude/engineering/decision.json)
- [docs/guide/08-deterministic-apply-and-persistence.md](../../docs/guide/08-deterministic-apply-and-persistence.md)
- [.claude/engineering/autonomy.py](../../.claude/engineering/autonomy.py)
- [docs/guide/09-decision-autonomy.md](../../docs/guide/09-decision-autonomy.md)
