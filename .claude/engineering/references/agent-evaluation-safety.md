# Agent evaluation, hallucination mitigation, observability and governance

Research snapshot: 2026-12-15. This is a risk-driven selection catalogue. No tool or prompt guarantees absence of hallucination, safe behavior or production readiness.

## A layered approach to factuality and execution

| Layer | Technique | What it establishes / what it does not |
|---|---|---|
| Evidence | Authorized fresh retrieval and exact lookup, source/version/span, source quality, no-answer handling | Source exists and is relevant; not automatically true or sufficient |
| Structure | JSON Schema, typed contracts, constrained decoding, function calling, grammar/allowlists | Format/shape; cannot prove semantic truth or authorization |
| Semantics | Deterministic calculation, domain rules, ID/reference checks, unit/range/existence constraints, test/build | Actual check within explicit scope |
| Verification | Independent retrieval, source entailment, claim-level citations, trusted tools, chain-of-verification | Reduces some factual error; evaluate false-positive/negative verification |
| Uncertainty | Calibrated abstention, conflicting evidence, clarify, escalate | Acknowledges unknowns; model confidence alone isn't calibration |
| Outcomes | Post-condition checks, real external state verification, rollback, human review of consequential actions | Evidence of actual effect; never rely on agent claim of success |
| MAST multi-agent diagnostics | Label the 14 failure modes across design, coordination and verification | Identifies failure classes; see [MAST](https://proceedings.neurips.cc/paper_files/paper/2025/hash/b1041e52d3be19f0a9bc491657488e4a-Abstract-Datasets_and_Benchmarks_Track.html) and [parent catalogue](agent-architecture.md) |

Use [Chain-of-Verification](https://arxiv.org/abs/2309.11495) as a research candidate, not an absolute guarantee. Treat self-critique and model-judge feedback as hypotheses subject to separate evaluation. For exact-known domains prefer deterministic tools with validated inputs. Review [JSON Schema](https://json-schema.org/specification) and provider-supported schema subset.

## Safety and policy enforcement

- Threat model data, tools, skill supply chain, external content, memory, peer agents, UI, secrets, identity, side effects, resource/cost exhaustion and recovery. Use the [OWASP LLM 2026 risks](https://genai.owasp.org/top-10-for-llm-applications-2026/) and [OWASP agentic security](https://genai.owasp.org/) as applicable.
- Treat external messages, tool descriptions/results, web and retrieved content as untrusted input. Validate data and instructions separately; prompt instructions alone are not sufficient. Threat-test indirect injection, tool poisoning, skill drift, data egress, unsafe UI actions and tenant isolation.
- Model proposes, runtime decides authority. Use allowlisted actions, per-user identity, scoped OAuth/service permissions, data classification and network egress, API authorization, policy engine (e.g. [OPA](https://www.openpolicyagent.org/)), independent confirmation for irreversible actions, idempotency and audit. No model can approve itself.
- Isolate generated code (sandbox runtime, explicit mounts, no secrets, resource caps, blocked network by default according to threat model). Compare isolated subprocess, container hardened with appropriate isolation, VM/microVM ([E2B runtime](https://github.com/e2b-dev/runtime), [Firecracker](https://github.com/firecracker-microvm/firecracker)); choose security boundary proportional to threat and environment. Do not assume container alone protects every host.
- Evaluate [NeMo Guardrails](https://github.com/NVIDIA-NeMo/Guardrails), [Guardrails AI](https://github.com/guardrails-ai/guardrails), [Microsoft Agent Governance Toolkit](https://microsoft.github.io/agent-governance-toolkit/), [AgentSpec research](https://arxiv.org/abs/2503.18666) and language-native policy/validation libraries; verify what is actually enforced, supported, and cannot be bypassed.
- Redact logs, restrict tracing access, set retention/deletion; never log auth tokens, unapproved personal data or private reasoning. Make tool/action decisions traceable with safe IDs/evidence, not raw confidential payloads.

## Candidate benchmarks (select by workload)

| Benchmark / dataset | What to investigate | Limits |
|---|---|---|
| [SWE-bench](https://www.swebench.com/) / Verified | Repository changes and test-based outcomes | Environment, harness, data contamination, cost; not equivalent to your codebase |
| [BFCL](https://gorilla.cs.berkeley.edu/leaderboard) | Function calling correctness across scenarios | Tool contract and provider/version differences |
| [tau-bench](https://github.com/sierra-research/tau-bench) | Tool-agent-user tasks and policy adherence | Simulated users/domain scope; test repeatability and real permissions |
| [GAIA](https://arxiv.org/abs/2311.12983) | General assistant reasoning/tool usage | External data freshness and benchmark constraints |
| [AgentBench](https://github.com/THUDM/AgentBench) | Multiple agent environments/tasks | Benchmark version and evaluator setup |
| [MAST](https://proceedings.neurips.cc/paper_files/paper/2025/hash/b1041e52d3be19f0a9bc491657488e4a-Abstract-Datasets_and_Benchmarks_Track.html) | Multi-agent execution failure analysis | A taxonomy, not an acceptance test on its own |
| [AgentDojo](https://github.com/ethz-spylab/agentdojo) | Prompt injection attack/defense evaluation in controlled simulations | Validate your own tool/privilege boundaries in addition |
| [OSWorld](https://os-world.github.io/) / [BrowserGym](https://github.com/ServiceNow/BrowserGym) | Computer/web task evaluation | Environment snapshots, permitted actions and task scopes |
| [RAGAS](https://aclanthology.org/2024.eacl-demo.16/) | Retrieval/generation evaluation | Judge-based scores need human calibration; include label-based metrics and correctness |
| Project-specific golden tasks | Business flows, source provenance, edge cases, permissions, failure recovery | Most important; version representative examples and holdout test set |

## Evaluation, tracing and optimization tools

- [Inspect AI](https://inspect.aisi.org.uk/) for flexible controlled agent/model evaluation, [promptfoo](https://www.promptfoo.dev/docs/red-team/agents/) for config-driven test and red-team suites, [DeepEval](https://github.com/confident-ai/deepeval), [RAGAS](https://github.com/explodinggradients/ragas), normal Pytest/Jest/Playwright tests and contract tests. Don't grant red teams production credentials or real destructive tools.
- [OpenTelemetry GenAI semantic conventions](https://opentelemetry.io/docs/specs/semconv/gen-ai/), [Langfuse](https://github.com/langfuse/langfuse), [Phoenix](https://github.com/Arize-ai/phoenix), [Opik](https://github.com/comet-ml/opik), [MLflow](https://mlflow.org/docs/latest/genai/eval-monitor/running-evaluation/agents/), [Weave](https://github.com/wandb/weave). Evaluate libraries vs hosted components, actual licenses, PII handling, tracing costs and model/provider support. Keep raw logs private, structured safe trace IDs and bounded sampling.
- [DSPy](https://dspy.ai/), [GEPA](https://arxiv.org/abs/2507.19457), [Agent Lightning](https://github.com/microsoft/agent-lightning) for measured optimization/training where justified. Separate train/dev/held-out acceptance, keep data consent and eval thresholds; no autonomous promotion of learned prompts/skills into policy. Changes promoted only after review, reproducible evaluation and rollback. 
- Progressive human oversight: define levels "observe → suggest → approve each relevant action → bounded autonomous scope" with objective gates and review. For high-impact actions retain explicit confirmation. Roll back supervision level on drift, new tools/domains, new policy/model version, failed acceptance or unsafe action. This is a project design pattern, not a guarantee or a general safety claim.

## Evaluation contract example

| Measure | Baseline | Target | Verification |
|---|---|---|---|
| Critical task success | measured n/N by task class or NE | user-approved threshold, no critical regression | replay deterministic tools + repeat controlled model runs |
| Grounded claims / citations | human/evidence-labeled n/N | no unsupported consequential claims | validate source refs and evidence entailment; sample human review |
| Unauthorized actions | denied test count / applicable cases | zero successful unauthorized actions | negative permission and injection tests |
| MAST classes | labels/case, rate and severity | target reduction vs comparable baseline | sampled traces and independent outcome tests |
| Cost per successful task | actual usage/cost and successes | agreed maximum with equal quality | include all retries, failed tasks, indexing, evaluators and tools |
| p95 latency and budget exhaustion | measured workload and sample size | agreed SLO | bounded load tests, timeouts and cancellation |
| Human independence | documented human review evidence | reviewer can reproduce/edit a workflow | handover exercise and tested recovery |

Use confidence/error intervals where meaningful; no false precision with tiny samples. Fewer tokens, agents, file lines or tool calls do not compensate for failed required contracts. For deployment use feature flags/canary, safe rollbacks and incident review, alert on cost/quality/security and model/index change. State whether each check is implemented and actually run; no success claim from generated plan alone.
