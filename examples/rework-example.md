# Example: rework an existing application, including ZIP input

**Illustrative agent workflow.** The goal is to preserve behaviour and make working software maintainable, not rebuild the application for the agent's convenience.

## Request

> This ZIP contains a working Python/HTML application. Audit it and rework it into human-maintainable modules without changing existing features. Extract embedded JavaScript, CSS, hardcoded UI text and configuration. Let me choose the target architecture. Preserve the original and prove behaviour is unchanged.

## 1. Expected audit before editing

If given a ZIP, inspect archive entries before extraction: reject traversal paths, absolute paths and unexpected symlinks or executables; extract into a new disposable directory, not into an existing checkout. Preserve the original ZIP and create a Git baseline or separate working copy. Do not execute unreviewed archive scripts. If the file contains secrets, keep it local and replace secrets with environment references only after reviewing their use.

The agent should report the existing tree, how to launch it, supported behaviours/contracts, current Git status if available, missing tests, likely duplicated logic, hardcoded text/configuration and architectural coupling. Run or design characterization tests and record the original result. Perform a read-only `quality.py audit`; the audit is a debt inventory, not acceptance.

Example audit summary (illustrative, not measured):

| Issue | Refactoring proposal | Evidence needed |
|---|---|---|
| Embedded CSS and inline style attributes | Move style tokens/classes to stylesheet | Same layout at relevant viewport sizes |
| Inline event handlers and embedded scripts | Move browser behaviour to JS module | Same button actions, keyboard events and accessibility |
| Literal UI labels | Resolve through existing or approved content resources | Same text/locales and accessible names |
| Business rules mixed into route/UI | Extract a cohesive use case/domain function | Same inputs, errors, persistence and API output |

## 2. Ask the human to choose

Present at least the viable options: retain the current framework with small feature-based modules; move to an explicitly selected layered/vertical-slice design; migrate to a new framework only if there is evidence it is necessary. A working legacy codebase should not be overwritten by a generic generator. Record the approved retention or migration and get human approval of any historical baseline allowances.

Example approval: “Retain the current Python framework and API; modularize by feature; do not change the database format, endpoints or UI design; allow no new debt.”

## 3. Before/after rework slice

Before: the template contains style, event behaviour and a literal accessible label.

```html
<button style="color: red" onclick="saveTask()">Save</button>
<script>
  function saveTask() { /* existing behaviour */ }
</script>
```

After: the template uses an external class, content resources and an external module. Example syntax assumes a server-rendered template with an approved localization provider.

```html
<link rel="stylesheet" href="/static/css/tasks.css">
<button id="save-task" class="task-save">{{ ui.save }}</button>
<script type="module" src="/static/js/tasks.js"></script>
```

```css
/* static/css/tasks.css */
.task-save { color: red; }
```

```javascript
// static/js/tasks.js
import { saveTask } from "./task-actions.js";

document.querySelector("#save-task").addEventListener("click", saveTask);
```

```json
{
  "save": "Save"
}
```

The example shows separation, not a fully runnable app: the template provider must load the locale resource, the external module must retain the actual original behaviour, and framework asset paths should use its existing conventions. Do not merely add a placeholder interpolation to fool the validator. Verify the resultant text, accessibility, CSS, browser behaviour and underlying API.

## 4. Incremental rework and evidence

- Slice 1: extract CSS and preserve screenshot/DOM behaviour.
- Slice 2: extract JavaScript and keep events/accessible names.
- Slice 3: extract text/configuration to approved resources; test localization.
- Slice 4: separate a business rule or persistence dependency; keep existing public contracts.
- After each slice: run the characterization tests and actual stack lint/build; run `python3 .claude/engineering/quality.py check`. Review new blocking findings against the approved baseline.

If the agent detects violations, it routes through code-rework and quality-enforcement, fixes the cause, and revalidates instead of changing the policy. If the limit is reached, it records BLOCKED and shows what remains. Keep the original ZIP, working Git branch and rollback points until the human accepts the result.

## Expected handover

A changed-file/tree summary, before/after evidence, exact commands/status, remaining approved debt, known limitations, how to run/modify the app and a rollback plan. No claim of behavioural preservation solely because syntax or the starter gate passes.

Return the refactored project/archive only after reviewing the diff and test evidence. The GAICA installer targets a directory; it does not automatically extract ZIP files or rewrite legacy projects itself.
