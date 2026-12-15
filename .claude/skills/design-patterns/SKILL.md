---
name: design-patterns
description: Use when recurring creation, composition, integration, lifecycle or behavioral problems justify evaluating a named design pattern.
---

# Choose patterns only when they solve a measured problem

See [pattern catalogue](../../engineering/references/patterns.md) for all requested pattern references and anti-patterns. Match actual need, not checklist.
- Construction: Factory Method for variable creation; Builder for legitimately complex assembly; Singleton only for demonstrably unique lifecycle (prefer explicit shared instance/DI over global mutable state).
- Composition: Adapter translates interfaces; Decorator adds composable behavior; Facade offers smaller API.
- Behavior: Strategy selects interchangeable behavior; Observer sends notifications with clear lifetime; Command packages actions when queuing, undo or dispatch matters.

Record problem, simpler alternatives, selected pattern, example caller, ownership, failure behavior and tests. Prefer idiomatic functions/closures/protocols over ceremonial GoF classes. Remove a pattern if it costs more comprehension than it saves. Do not add a dependency just to implement a pattern. Significant decisions go in ADR; routine local design is covered by code review.
