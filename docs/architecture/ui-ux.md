# 18 · UI/UX and design systems

Frontend design from evidence-based design-system selection to platform-aware implementation and independent visual verification.

[Architecture atlas](README.md) · [Interactive HTML](ui-ux.html) · [Standalone SVG](diagrams/ui-ux.svg) · [Graphviz DOT](diagrams/ui-ux.dot)

![18 · UI/UX and design systems block diagram](diagrams/ui-ux.svg)

**Clickable diagram:** open the HTML file from a downloaded repository in a browser, or use the static web deployment. GitHub Markdown image previews do not preserve embedded SVG hyperlink interaction. These equivalent text links work on GitHub:

- [Design system discovery](ui-ux.md#discovery) — research / compare
- [Selection and sealed design contract](ui-ux.md#contract) — approved selection
- [Specialist skills and routing](ui-ux.md#skills) — specialist routing
- [Responsive and native-platform experience](ui-ux.md#mobile) — desktop / Android / iOS
- [Visual quality and accessibility](ui-ux.md#verification) — checks / receipts
- [Documentation and acceptance](ui-ux.md#publication) — CI / Pages

<a id="discovery"></a>
## Design system discovery

Evaluate the existing project system first, then research alternatives using the frontend discovery catalogue, including OpenDesign references where relevant. Check compatibility, maintenance, licensing, accessibility, platform fit and revision. Discovery seeds are not installation approvals.


<a id="contract"></a>
## Selection and sealed design contract

Select an APPLY candidate and document revision, rationale, token source, typography, spacing, color roles, components, responsive strategy, interaction patterns, accessibility target, verification strategy and exceptions. Seal the contract with the plan.


<a id="skills"></a>
## Specialist skills and routing

design-system-selection evaluates candidates; frontend-design implements approved tokens and reusable components; visual-quality-audit reviews evidence and regressions. agentic-ui applies additionally to agent interfaces. Consult the frontend discovery catalogue for external skills and evaluate them before use.


<a id="mobile"></a>
## Responsive and native-platform experience

Design for desktop and mobile separately where interaction patterns differ. For Android consider Material navigation, back behavior and gestures; for iOS consider platform navigation, safe areas and swipe behavior. A responsive website or PWA is not automatically a native app. Test actual target devices or emulators.


<a id="verification"></a>
## Visual quality and accessibility

Map design tokens, accessibility, responsive layout, interaction and visual regression to approved executable checks. Inspect screenshots, keyboard and touch flows, focus, contrast and layout at representative viewports. Finish reruns mapped checks and binds receipts to final inventory. Receipts establish execution metadata, not semantic visual quality or real-device coverage.


<a id="publication"></a>
## Documentation and acceptance

Update the canonical atlas, regenerate HTML, Markdown, SVG and DOT, run CI, publish GitHub Pages and verify the served revision and navigation. Do not claim completion from a successful build alone.

## Implementation and further reading

- [docs/guide/frontend-design.md](../../docs/guide/frontend-design.md)
- [.claude/engineering/references/frontend-design.md](../../.claude/engineering/references/frontend-design.md)
- [.claude/skills/design-system-selection/SKILL.md](../../.claude/skills/design-system-selection/SKILL.md)
- [.claude/skills/frontend-design/SKILL.md](../../.claude/skills/frontend-design/SKILL.md)
- [.claude/skills/visual-quality-audit/SKILL.md](../../.claude/skills/visual-quality-audit/SKILL.md)
- [.claude/engineering/design_contract.py](../../.claude/engineering/design_contract.py)
- [.claude/engineering/visual_evidence.py](../../.claude/engineering/visual_evidence.py)
