# Example: greenfield Python web application

**Illustrative agent workflow**, not a recording of a live Claude/Codex conversation. This example assumes a small internal task manager with a localized browser UI and REST API.

## Request

> Build a Python task manager with a database, REST API and a browser UI. Keep it simple enough for another developer to maintain. Use GAICA. Do discovery before creating application files. Show me options and let me choose.

### Expected first response — no application source writes

The agent should inspect your repository and needs, consult the scaffolding catalogue, verify actual sources/versions/licenses, then propose choices like these. This example lists candidates, not current verified versions or an approved template.

| Option | Tooling to investigate | Architecture | Why choose it |
|---|---|---|---|
| A: Minimal native | [uv init](https://docs.astral.sh/uv/concepts/projects/init/) plus reviewed Python web framework | Modular monolith, small layers | Low dependency count and clear ownership. More project conventions to establish. |
| B: Batteries included | [Django startproject/startapp](https://docs.djangoproject.com/en/stable/intro/tutorial01/) | Django MVT apps; use framework conventions | Useful if admin, forms and authentication are central. More built-in framework conventions. |
| C: Full-stack template | [Full Stack FastAPI Template](https://fastapi.tiangolo.com/project-generation/) | Backend/frontend modules | Useful if separate frontend, database, authentication and deployment features are needed. May be too large for a small app. |

An expected response would end with a decision request: **“Which option should I use? I recommend A for the stated constraints. I will not run a generator until you approve the exact framework/tooling, template source and intended module boundaries.”**

If the user picks a richer template, the agent should inspect the generated features and dependencies, preserve native conventions and explain any proposed pruning.

## Human approval

Example response:

> Choose A. Use a simple server-rendered Python web framework, a modular monolith, SQLite for this prototype and localized content. Approve only compatible verified tooling. Show me the final module boundaries and test commands before coding.

After the final recommendation is reviewed, the human records the exact choice in the ADR and `decision.json`. The chosen versions and install command must come from real discovery, not this example. See [the how-to](../docs/how-to.md).

## Expected implementation structure

A possible shape after selection and approval, adjusted to the actual framework. Do not impose this tree blindly:

```text
task-manager/
├── pyproject.toml                 # dependencies and tools
├── src/task_manager/
│   ├── app.py                     # composition/bootstrap
│   ├── tasks/
│   │   ├── domain.py              # task rules
│   │   ├── service.py             # use cases
│   │   ├── repository.py          # storage boundary
│   │   └── routes.py              # HTTP adapter
│   ├── infrastructure/
│   │   └── sqlite_tasks.py         # storage implementation
│   ├── templates/
│   │   └── tasks.html              # HTML structure
│   ├── static/
│   │   ├── css/tasks.css           # styling
│   │   └── js/tasks.js             # browser behaviour
│   └── locales/
│       └── en.json                # UI strings
├── tests/
│   ├── test_task_rules.py
│   └── test_task_routes.py
└── docs/
    └── adr/0001-architecture.md
```

A good solution separates meaningful responsibilities. A five-line CRUD route does not need ten classes; introduce adapters or patterns only when the problem warrants them. Frameworks may use different layouts; the selected ADR decides.

### First implementation slice

Create, display and complete a single task. Verify the domain rule, persistence, API contract and UI behaviour. Keep public labels in the selected localization provider; keep CSS and browser behaviour out of templates. Use approved configuration for environment-dependent values rather than embedding secrets, URLs or environment-specific paths.

Expected handoff: source links and chosen versions in the ADR; tests actually run; lint/build as configured; no new blocking findings; a small reviewed diff. A next slice can add filters or persistence changes without replacing this first one.

## What should not happen

- Run an arbitrary template generator before approval.
- Build a single file containing all HTML, CSS, JS, UI strings and domain rules.
- Invent an unnecessarily complex architecture or introduce a pattern solely because it appears in the catalogue.
- Mark a task complete when a gate, test or build failed.
- Turn the illustrative folder tree into a mandatory hierarchy for every project.

See the [quality gate demo](quality-gate-demo.md) for what deterministic validation actually detects.
