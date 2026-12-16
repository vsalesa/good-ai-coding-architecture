# Good AI Coding Architecture governance

For every software task, read .claude/skills/good-ai-coding-architecture/SKILL.md and resolve applicable routes from .claude/engineering/routes.json. Load applicable skill bodies before writing.

New projects and substantial architectural migrations require read-only ecosystem research, comparison of scaffolds and architectures, and explicit human selection before source writes. Existing approved designs may be reused. Conduct an audit and preserve current behavior before code rework.

Use independent validators (python3 .claude/engineering/quality.py check), language-specific linting, tests and build. Never bypass or weaken rules, baseline or tests. Resolve new violations through code-rework; if blocked, preserve state and report failure. Use durable approvals and ADRs rather than conversational memory alone. Do not equate starter gate success with full verification.

For new or structural rework: run configuration inventory, discover and evaluate related skills and recommend necessary installations, select architecture patterns/scaffolds and deterministic tools, then generate a visual preimplementation report. Human review of the report precedes source changes; do not auto-approve or treat earlier task approvals as permission for a new architecture.

With `require_workflow` enabled, use the installed `workflow.py` controller. Initialize or resume, research every generated candidate, pass `plan`, seal the reviewed plan, obtain human approval, then start/apply/verify ordered slices and finish. The controller validates structural coverage, not truth of research. Never replace the matrix or skip a required step.

Use the human-selected autonomy policy (`workflow.py autonomy`); run `review` on the completed plan and ask only required decisions. Do not modify the policy or self-acknowledge decision IDs. The final exact human approval remains mandatory.
