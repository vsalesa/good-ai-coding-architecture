# Runtime, orchestration, reasoning and autonomy patterns

Research snapshot: 2026-12-15. Pattern selection starts from a deterministic task baseline, not a particular framework. The agent should investigate whether each applicable family improves the project; discard or defer with rationale otherwise. Use [Anthropic's workflow guide](https://www.anthropic.com/engineering/building-effective-agents) and the [2026 architecture survey](https://link.springer.com/article/10.1007/s10462-025-11422-4) as starting points, not prescriptions.

## Control flow and cooperation

| Pattern | Appropriate situation | Control / failure modes |
|---|---|---|
| Function / rule-based / DAG workflow | Exact operations and known transitions | No LLM for routine exact decisions; test pure functions and edges |
| State machine / hierarchical state graph | Branching, retries, approvals, resumable long tasks | Explicit typed transitions, terminal states, checkpoints and event contracts |
| Routing / classifier / model cascade | Distinct task categories and complexity | Deterministic rules where possible; confidence and uncertainty escalation |
| ReAct | Unknown next operation until tool observation arrives | Bound iterations, tool calls and context; validate real action/results | 
| Planner → executor → verifier | Tasks with known dependency structure after planning | Structured plan and dependency order; replan on evidence; no unapproved scope drift |
| Tool as subagent vs handoff | Specialist performs bounded task or becomes new owner | Typed input/output; explicit trust, who owns final result and user/session |
| Orchestrator-workers / supervisor | Dynamic decomposition; specialists need isolated context | Shared budget, artifacts, explicit join, timeout and escalation |
| Parallel fan-out/fan-in | Truly independent checks or retrieval | Bound concurrency, deterministic merge, handle partial failure/cancellation |
| Blackboard / shared task board | Shared work products and dependencies | Versioned artifacts, optimistic concurrency/locks, conflict reconciliation, role access |
| Hierarchical team / manager-worker | Independently scoped large work packages | Limit nesting, roles, delegation and shared budget; validate outputs at boundaries |
| Debate / ensemble / consensus | Independent candidate answers improve accuracy on evaluated tasks | Model errors can be correlated; ground claims and independently check results; never confuse votes with truth |
| Evaluator-optimizer / bounded critique | Objective feedback yields demonstrable improvement | Independent acceptance tests first; no changing evaluation rules; stop on no progress |
| Event-driven agents / actor model | Distributed async jobs and independently scaling components | Durable event IDs and contracts, idempotency, retries, dead-letter, tracing |
| Human-in-loop, approval checkpoint | High-impact/uncertain operations | External approval logic, exact action+identity+scope, timeout/cancel and safe fallback |
| Progressive autonomy | Lower supervision only after measured repeatable reliability | Stage gates, rollback and automatic escalation on drift; never delegate authority silently |

## Advanced reasoning/action research to evaluate

These are research patterns or training techniques, not features of every provider. Do not collect hidden model reasoning. Use structured plans/candidate artifacts and observable verification. Benchmark quality, token cost, latency, failures, permissions and reproducibility on your workload.

| Research technique | Design use / tradeoff | Primary source |
|---|---|---|
| ReAct | Alternate bounded action proposals and observations; dynamic exploration | [Yao et al.](https://arxiv.org/abs/2210.03629) |
| ReWOO | Plan a set of tool calls then execute, reducing repeated context; less adaptive if observations alter the plan | [Xu et al.](https://arxiv.org/abs/2305.18323) |
| LLMCompiler | Plan/distribute independent function calls as dependency DAG; latency vs orchestration complexity | [Kim et al.](https://arxiv.org/abs/2312.04511) |
| PAL / program-aided reasoning | Delegate exact computation to runtime; prefer predefined deterministic tools and sandbox generated code | [Gao et al.](https://arxiv.org/abs/2211.10435) |
| CodeAct | Express combined actions as executable programs; requires strict isolation | [Wang et al.](https://arxiv.org/abs/2402.01030) |
| Toolformer | Research on learning to invoke tools; relevant to model training, not a runtime API | [Schick et al.](https://arxiv.org/abs/2302.04761) |
| Tree of Thoughts | Search alternative candidates and evaluate branches; expensive and requires reliable evaluator | [Yao et al.](https://arxiv.org/abs/2305.10601) |
| Graph of Thoughts | Explore and combine candidate artifacts as a graph; extra evaluation/coordination cost | [Besta et al.](https://arxiv.org/abs/2308.09687) |
| Language Agent Tree Search (LATS) | Search action trajectories with feedback; relevant for hard branching tasks, not routine CRUD | [Zhou et al.](https://arxiv.org/abs/2310.04406) |
| Reflexion | Record feedback for later attempts without assuming correctness; scope, validate and age feedback | [Shinn et al.](https://arxiv.org/abs/2303.11366) |
| Chain-of-Verification | Generate verification checks and independently seek evidence before final claims | [Dhuliawala et al.](https://arxiv.org/abs/2309.11495) |
| DSPy / prompt or program optimization | Declarative modules, measured optimization on training/dev sets; holdout and safety tests remain essential | [DSPy](https://dspy.ai/) |
| GEPA | Reflective prompt evolution; cost, data and validation risks must be evaluated | [GEPA paper](https://arxiv.org/abs/2507.19457) |
| Agent Lightning | Train/optimize agents from instrumentation and feedback; advanced experiment only with authorized training data, holdout and rollbacks | [Microsoft Agent Lightning](https://github.com/microsoft/agent-lightning) |

## Production runtime architecture

- **Ports/adapters:** thin command/API/UI entrypoints, application orchestration, pure domain rules, typed state/contracts, model provider adapters, tool gateway, retrieval ports, persistence/checkpoints and independent eval/test modules. Version prompts outside executable code; no hardcoded provider or secrets. Use native typed bindings, schema generation, established workflow libraries.
- **Durable execution:** separate deterministic workflow transitions from nondeterministic LLM/tool activities; record actual results with stable IDs; configure leases, retries/backoff, idempotency, deadlines, checkpoints/compensation, crash recovery, cancellation and clear terminal status. Review [Temporal](https://docs.temporal.io/activities), [LangGraph](https://docs.langchain.com/oss/javascript/langgraph/thinking-in-langgraph), existing queue/workflow engines. Do not re-run a consequential operation just because a model response was lost.
- **Long-horizon harness:** persistent task list, artifact registry, versioned state/decisions, replay or resume from last durable checkpoint, bounded slices, periodic test/verification, fresh context with evidence links. [Effective harnesses for long-running agents](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents). Context reset must not erase permissions or unfinished failures.
- **Gateway and serving:** provider-neutral model interface where beneficial, response format abstraction, token budgets, retries and routing by risk/difficulty, request IDs, credential isolation and audit trails. Compare native SDK, [LiteLLM](https://github.com/BerriAI/litellm), [vLLM](https://github.com/vllm-project/vllm), [SGLang](https://github.com/sgl-project/sglang), [llama.cpp](https://github.com/ggml-org/llama.cpp) for local-serving tasks; verify model support, hardware, quantization accuracy, licensing, context length, concurrency, privacy and operational ownership. Local inference does not automatically mean safe data handling.
- **Computer and coding agents:** native CLI/API first, deterministic browser automation with [Playwright](https://playwright.dev/), carefully evaluated agent-based web automation with [Stagehand](https://github.com/browserbase/stagehand) or [browser-use](https://github.com/browser-use/browser-use) where dynamic interactions genuinely require model assistance. Never bypass site controls, approval, authentication or user data scope. For arbitrary code tools use isolated runtime, scoped files, capability/egress limits, time/memory limits, no ambient production credentials.
- **Multi-agent:** review MAST traces and compare a single-agent baseline. Typed artifacts and task constraints first; only use parallel agents if tasks are independent and budget justified. Treat messages as untrusted evidence. Use A2A only if cross-service interoperable delegation needed; in-process function/task call may be better.

Required plan evidence: current/target state machine, tool call sequence, ownership, failure/approval transitions, budgets, retry/timeout/cancel behavior, tool and skill selection, decision rationale, measured baseline and proposed targets. See the [open-source landscape](agent-open-source-landscape.md).
