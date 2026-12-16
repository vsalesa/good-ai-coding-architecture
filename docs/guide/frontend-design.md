# Frontend design systems and UX/UI

GAICA separates design-system selection, frontend implementation and visual quality audit. Agentic interfaces additionally use agentic-ui.

## Workflow

1. Detect the frontend profile and consult the frontend discovery catalogue.
2. Evaluate every generated candidate, including the existing design system. Register additional candidates with the existing discovery mechanism.
3. Select an APPLY design-system candidate and complete the generated design_contract in the planning draft.
4. Review the rendered contract and seal the plan using the existing approval workflow.
5. Implement within approved slices, reusing components and semantic tokens.
6. Run approved executable checks, record visual evidence and rework failures before handover.

## Design contract

The contract records candidate identity, revision, rationale, token source, typography, spacing, color roles, components, responsive strategy, interaction patterns, accessibility target, verification strategy and exceptions.

The controller validates the contract before sealing and approved execution. Its integrity is covered by the existing dossier hash. Structural validation does not establish visual compliance.

## External references

See [frontend discovery catalogue](../../.claude/engineering/references/frontend-design.md). External references are discovery seeds, not preapproved installations. Review actual revisions, licenses and permissions using skill-discovery.

## Verification boundaries

Automatic candidate obligations cover JavaScript/TypeScript web, static web and native mobile profiles. Detection is heuristic and requires confirmation. The contract must map each of design_tokens, accessibility, responsive_layout, interaction and visual_regression to nonempty lists of approved executable check IDs scheduled in implementation slices. These mappings are sealed with the plan. Passing a command is not proof of adequate test coverage; inspect the actual assertions and evidence. Native mobile checks should cover platform navigation, gestures and accessibility on appropriate devices or emulators. Do not claim screenshots, accessibility or native-platform behavior were verified without actual evidence.
