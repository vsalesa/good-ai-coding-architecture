# Good AI Coding Architecture governance

For every software task, read .claude/skills/good-ai-coding-architecture/SKILL.md and resolve applicable routes from .claude/engineering/routes.json. Load applicable skill bodies before writing.

Use GCR as the default context retrieval step for software tasks, before opening optional engineering references. After classifying the task against the route registry and any active workflow state, run `python3 .claude/engineering/gcr.py --root . --skills-root ".claude/skills/" context --flow FLOW --query TASK` from the project root (replace FLOW and TASK with actual values; pass the task as a single safely quoted argument, use `--write` for source writes and repeat `--domain` for applicable domains). Read the complete mandatory skills returned in `required`; treat `optional` as supporting evidence only. If GCR fails or evidence is insufficient, read the mandatory skills and relevant canonical references directly. Do not infer approval from retrieval or skip any workflow gate. FTS5/BM25 works by default; QMD is used only if explicitly enabled and ready.

New projects and substantial architectural migrations require read-only ecosystem research, comparison of scaffolds and architectures, and explicit human selection before source writes. Existing approved designs may be reused. Conduct an audit and preserve current behavior before code rework.

Use independent validators (python3 .claude/engineering/quality.py check), language-specific linting, tests and build. Never bypass or weaken rules, baseline or tests. Resolve new violations through code-rework; if blocked, preserve state and report failure. Use durable approvals and ADRs rather than conversational memory alone. Do not equate starter gate success with full verification.

For new or structural rework: run configuration inventory, discover and evaluate related skills and recommend necessary installations, select architecture patterns/scaffolds and deterministic tools, then generate a visual preimplementation report. Human review of the report precedes source changes; do not auto-approve or treat earlier task approvals as permission for a new architecture.

With `require_workflow` enabled, use the installed `workflow.py` controller. Initialize or resume, research every generated candidate, pass `plan`, seal the reviewed plan, obtain human approval, then start/apply/verify ordered slices and finish. The controller validates structural coverage, not truth of research. Never replace the matrix or skip a required step.

Use the human-selected autonomy policy (`workflow.py autonomy`); run `review` on the completed plan and ask only required decisions. Do not modify the policy or self-acknowledge decision IDs. The final exact human approval remains mandatory.

When the active harness is Claude Code and a decision genuinely requires the user to select among alternatives, MUST use the native `AskUserQuestion` tool instead of a text-only numbered menu. Batch related choices within the tool limits, explain the recommendation and trade-offs, and wait for the user selection. Do not ask delegated decisions. If the tool is unavailable, state that explicitly and use a concise text fallback; do not pretend a selection was made. Native selections do not replace GAICA's final independent approval of the sealed report, exact hashes and required decision IDs.
