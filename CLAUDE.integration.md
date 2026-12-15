# Good AI Coding Architecture governance

For every software task, read .claude/skills/good-ai-coding-architecture/SKILL.md and resolve applicable routes from .claude/engineering/routes.json. Load applicable skill bodies before writing.

New projects and substantial architectural migrations require read-only ecosystem research, comparison of scaffolds and architectures, and explicit human selection before source writes. Existing approved designs may be reused. Conduct an audit and preserve current behavior before code rework.

Use independent validators (python3 .claude/engineering/quality.py check), language-specific linting, tests and build. Never bypass or weaken rules, baseline or tests. Resolve new violations through code-rework; if blocked, preserve state and report failure. Use durable approvals and ADRs rather than conversational memory alone. Do not equate starter gate success with full verification.
