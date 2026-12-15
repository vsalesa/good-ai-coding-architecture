---
name: agent-evaluation-safety
description: Design agent evaluations, MAST, groundedness, hallucination and tool verification, red teaming, observability, budgets, human approval and safe learning.
---

# Evaluate outcomes and enforce risk boundaries

Read the [evaluation, security and operations catalogue](../../engineering/references/agent-evaluation-safety.md). Select relevant task/outcome, tool use, retrieval, grounding, MAST, state recovery, latency, cost and security tests before implementation. Define acceptance thresholds and data usage with the human; assess both offline deterministic replay and controlled real-model runs. Preserve versioned evaluation data and baseline; never train/optimize on held-out acceptance tasks.

Prefer exact assertions, schema/semantic validation, real outcome checks and trusted evidence over self-judging. Use calibrated model judges and human sampling only where needed. For factual claims check citation existence and entailment, no-answer/uncertainty behavior, conflicting/stale sources and tool failures. For multi-agent systems classify trace failures against MAST; do not assume aggregate score implies reliable execution.

Protect against prompt injection, poisoned RAG/memory, tool or skill supply chain, exfiltration, unauthorized actions, repeated side effects and unbounded consumption. Use least privilege, sandboxing, egress controls, deterministic policy checks, user confirmation scoped to a specific action and identity, quotas and safe error handling. Test denial and cancel paths, never simulate an approval as genuine. Make logging safe and use trace IDs, model/tool/index versions, timing, outcome and token counters.

Evaluate suitable open-source test/trace tools and public benchmarks, plus representative project-specific tasks. External benchmarks do not replace business acceptance. For optimization or learning (DSPy, prompt evolution, reinforcement learning), use approved data, version changes, holdout evaluation, rollback and human review. Progressively decrease oversight only after repeatable evidence, with escalation and automatic return to stricter oversight on drift. Document scope, uncertainties and noncomparable results in the report.
