# AI agent architecture decision

Status: PROPOSED / APPROVED / SUPERSEDED
Workload / users / domain / data classifications:
Existing model, prompts, tool contracts, index, state and trace sources:
Requirements / critical decisions / failure cost / SLOs:
Evidence sources and versions:
Specialist skills searched/selected/rejected/recommended:
Architecture alternatives (deterministic, single agent, multi-agent) and comparative evidence:

## Chosen patterns
| Layer | Selected pattern/tool | Evidence and why | Rejected alternative | Risk / mitigation |
|---|---|---|---|---|
| Orchestration and state | | | | |
| Retrieval and knowledge | | | | |
| Memory and context | | | | |
| Token/model routing | | | | |
| Verifiers and fallback | | | | |
| Tool authority and human approvals | | | | |
| Observability and evaluation | | | | |

Current and proposed state graphs / RAG flow / trust boundaries:
Tool allowlist (typed contracts, scopes, side effects, confirmation, idempotency):
State persistence/recovery, cancellation, retry and stop criteria:
Maximum tokens/cost/time/steps per task and aggregate across agents:
Context and model routing, cache privacy/versioning:
Retrieval ACL, freshness, citation and abstention policy:
MAST trace classes, concrete risks and planned regressions:
Security tests and incident/rollback strategy:

## Evaluation contract (before and after same scope)
| Metric | Baseline evidence / NE | Target | Dataset, runs and reproducible command | Reviewer |
|---|---|---|---|---|
| Task success / critical behavior | | | | |
| Retrieval relevance / grounding | | | | |
| Correct and authorized tool actions | | | | |
| MAST failures (if applicable) | | | | |
| Cost per success / tokens / p95 | | | | |
| Injection / privacy / recovery | | | | |

Human approval of pattern selection / budget / tool permissions:
Link to visual preimplementation report and change IDs:
