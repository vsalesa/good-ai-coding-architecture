# Human takeover readiness

For each category record evidence, measured/qualitative, 0–5 score only when evaluated, and remaining gaps. Suggested weights: comprehension 20; navigability 15; cohesive modularity 15; docs 10; testing 10; diagnosis 10; externalization 5; reproducibility 10; AI independence 5. Weighted score = sum(weight * score/5) only when all applicable categories assessed; normalize if N/A and disclose.

| Task | Actual file/command | Result | Remaining gap |
|---|---|---|---|
| Install and run | | | |
| Locate a feature | | | |
| Change label/theme | | | |
| Change external endpoint | | | |
| Extend feature | | | |
| Diagnose failed integration | | | |
| Reproduce bug and run tests | | | |
| Build, deploy, roll back | | | |

Blocking gaps override score: inability to start/build, unresolved required gate/test results, absent critical configuration/operations knowledge. No fabricated evidence.

For rework, attach the [rework evidence contract](rework-evidence.md), BEFORE/AFTER scorecard captures with comparable scope, a behaviour contract ledger and remaining approved debt. A higher numerical result never overrides an unresolved required verification.
