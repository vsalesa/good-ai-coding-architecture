---
name: agent-runtime-patterns
description: Select bounded orchestration, state machines, ReAct, plan-execute, code agents, multi-agent coordination, durable workflows, model serving, gateways and harnesses.
---

# Prefer explicit control flow and measured autonomy

Read the [runtime and orchestration patterns](../../engineering/references/agent-runtime-patterns.md) and [reference projects](../../engineering/references/agent-open-source-landscape.md). Audit workload/state, compare deterministic workflows and simpler single-agent designs before multi-agent systems. For each research track record a decision and evidence; explore advanced approaches only if baseline performance or constraints justify it.

Model actions are proposals. Implement typed task states and transitions, tool action boundaries, durable checkpoints, idempotent jobs, deadlines, cancellation, retry/backoff, rate limits, concurrency controls and budgets outside the model. Use serializers/schema validation, tested state/workflow middleware and existing SDKs. Delegate only independent tasks and pass typed artifacts, not entire conversation histories. For agent-as-tool versus handoff, specify ownership of the final result.

Assess multiple alternatives from the catalogue: router, ReAct, planner/executor, parallel joins, orchestrator-workers, blackboard, evaluator loops, code act, tree search, reflection, ReWOO and LLMCompiler. Research recent primary work, but benchmark realistic tradeoffs instead of adopting research names by default. Apply MAST to multi-agent traces and define terminal conditions, failure recovery and verification.

Compare frameworks and runtime/serving options on features, platform, maintenance, observability, SDK versions, costs, support and license. Use appropriate existing scaffold, test harness and workflow primitives instead of recreating orchestration ad hoc. Record command-level deterministic tools and manual exceptions. Present selected state/sequence/data-flow diagrams and rollout/recovery plan before approval.
