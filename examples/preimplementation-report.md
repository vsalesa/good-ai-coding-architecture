<!-- GAICA-PREIMPLEMENTATION-REPORT v1 -->
# Example — modularize a legacy save page

**Status: PROPOSED — human approval required before implementation.**

Mode: rework | Architecture: Small feature-oriented web application with separate resources | Scaffold: Retain vanilla browser structure; no new framework

Goal: Separate presentation, interactions and content while retaining save behavior.

## Current architecture (observed / evidence gaps)

```mermaid
flowchart LR
  n_page["page.html: UI + CSS + JavaScript"]
```

| Component | Evidence / status |
| --- | --- |
| page.html: UI + CSS + JavaScript | examples fixture: embedded script, style, onclick and UI text |

## Proposed architecture (not implemented)

```mermaid
flowchart LR
  n_page["page.html"]
  n_css["styles.css"]
  n_module["save.js"]
  n_locale["messages.json"]
  n_page -->|"loads"| n_css
  n_page -->|"loads"| n_module
  n_module -->|"reads"| n_locale
```

| Component | Evidence / status |
| --- | --- |
| page.html | Proposed markup |
| styles.css | Proposed presentation |
| save.js | Proposed behavior |
| messages.json | Proposed labels |

## Measured BEFORE inventory

Snapshot: `f1e6ef4e5b214ee089e2dfb74c75683dc3941337954a6510d1850ea1adc979f0`

Scope: starter inventory; no lint/test/build or behavioural checks executed. This is not a behavior or acceptance result.

| Measure | Before |
| --- | --- |
| scanned_files | 1 |
| scanned_text_lines | 8 |
| raw_blocking_findings | 5 |
| effective_blocking_findings | 5 |

**Measured raw blocking findings by rule**

```text
WEB-EMBEDDED-CSS               ████████████████████████ 1
WEB-EMBEDDED-SCRIPT            ████████████████████████ 1
WEB-INLINE-EVENT               ████████████████████████ 1
WEB-INLINE-STYLE               ████████████████████████ 1
WEB-LITERAL-UI                 ████████████████████████ 1
```

| Category | Count |
| --- | --- |
| WEB-EMBEDDED-CSS | 1 |
| WEB-EMBEDDED-SCRIPT | 1 |
| WEB-INLINE-EVENT | 1 |
| WEB-INLINE-STYLE | 1 |
| WEB-LITERAL-UI | 1 |

| Largest scanned files | Lines |
| --- | --- |
| page.html | 8 |

## Skill discovery (performed before planning)

Status: UNAVAILABLE. Offline demonstration: actual external search not performed. These are candidates, not verified selections.

- Query: vanilla JavaScript architecture resource externalization
- Query: HTML AST migration accessibility
- Query: Playwright characterization tests

| Skill | Source | Revision | Selection | Reason | Evidence | Installation recommendation / approval |
| --- | --- | --- | --- | --- | --- | --- |
| Superpowers brainstorming | https://github.com/obra/superpowers | Not verified in fixture | recommend install | Useful for design alternatives and clarifying behavior; no runtime dependency | Illustrative upstream candidate; not invoked | Review upstream version and Claude marketplace; ask before installation. |
| Web design guidelines | https://github.com/vercel-labs/agent-skills | Not verified in fixture | defer | Evaluate accessibility guidance if UI review is in scope | Illustrative candidate; not searched in fixture | Verify exact skill and revision; suggest only if needed. |

## Superpowers / specialist evidence

| Skill | Status | Evidence |
| --- | --- | --- |
| brainstorming | not invoked | No host model in this fixture |

## Options and constraints

| Architecture / scaffold option | Evidence | Trade-off | Decision |
| --- | --- | --- | --- |
| Retain browser-native modules | page.html has no framework imports | Small change, no new dependencies | recommended |
| Adopt a frontend framework | No current framework requirement | More runtime/tooling and migration risk | reject for this fixture |

- Constraint: Synthetic fixture; no real user data
- Constraint: Keep browser behavior and no new runtime

- Unknown: Browser compatibility and save behavior have not been tested; external specialist availability is unverified.

## Selected architecture / design patterns

| Pattern | Source/evidence | Reason | Decision |
| --- | --- | --- | --- |
| Feature-oriented modules | Module responsibilities in current page | Separate UI resources without a framework migration | recommended |

## Reproducible tooling selection

| ID | Tool | Version | Source | Operation | Decision | Reason |
| --- | --- | --- | --- | --- | --- | --- |
| T1 | HTML AST codemod | Not verified | https://ast-grep.github.io/ | Investigate supported HTML grammar and extraction preview | defer | No approved installed codemod demonstrated for this tiny multi-resource extraction. |
| T2 | GAICA scorecard | 0.4.0 | https://github.com/vsalesa/good-ai-coding-architecture | python3 .claude/engineering/scorecard.py capture | use | Reproducible starter structural measurement; cannot prove browser behavior. |

## Planned changes (not executed)

**Planned changes by qualitative risk**

```text
low                            ████████████████████████ 1
medium                         ████████████████████████ 1
```

| Category | Count |
| --- | --- |
| low | 1 |
| medium | 1 |

**Planned changes by execution method**

```text
manual                         ████████████████████████ 1
tool check                     ████████████████████████ 1
```

| Category | Count |
| --- | --- |
| manual | 1 |
| tool check | 1 |

| ID | Change | Paths | Risk | Depends on | Method / tool IDs | Reason / manual exception | Contracts | Verification | Rollback |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C1 | Extract style, event and label resources | page.html, styles.css, save.js, messages.json | medium | — | manual: T1 | Manual exception for fixture: codemod support not verified; small extraction, review first. | B1 | Characterization test plus inspect resource references | Restore original fixture file and remove only generated resources. |
| C2 | Compare structural inventory | .hms-state/audit/after.json | low | C1 | tool check: T2 | Deterministic same-scope comparison | B1 | scorecard compare plus browser characterization | Keep original evidence; no product changes. |

## Behavior preservation

| ID | Expected behavior | Baseline evidence | Required test |
| --- | --- | --- | --- |
| B1 | Save button retains label and calls save once per activation | NE: source inspection only; browser characterization not executed | Record browser behavior before and after the extraction. |

## Targets (proposed, unmeasured until after implementation)

| Metric | Target | Verification |
| --- | --- | --- |
| Raw WEB inline / literal findings | 0 new; resolve fixture findings | Same scorecard policy before and after |
| Save behavior | Preserved | Verify browser characterization |

## Human review

- [ ] Review architecture, scope, tool methods, skill installations, risks and unknowns.
- [ ] Approve the exact report before source writes or executing generators.
- [ ] Preserve the BEFORE capture; verify contracts and AFTER metrics under identical measurement scope.

