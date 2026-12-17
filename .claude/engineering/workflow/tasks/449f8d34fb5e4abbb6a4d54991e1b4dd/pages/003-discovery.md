# Skills, discovery and specialist evidence

Page 4 of 28 · [Contents](../report.md) · [Previous](002-baseline.md) · [Next](004-selection.md)

## Skill discovery (performed before planning)


Status: SEARCHED. SEARCHED: ai-agent-architecture and architecture-discovery skills loaded and fully consulted. All 16 agent research tracks classified. Native anthropic SDK + APScheduler selected over LangGraph per KISS. MSAL service principal selected for autonomous M365 auth. No additional skill installation required for initial implementation.

- Query: AI agent M365 Outlook email extraction Python structured output
- Query: msgraph-sdk-python mail reading autonomous agent authentication
- Query: MSAL Python client_credentials M365 service principal autonomous
- Query: APScheduler Python batch scheduling cron
- Query: Pydantic structured output validation Claude tool_use extraction

| Skill | Source | Revision | Selection | Reason | Evidence | Installation recommendation / approval |
| --- | --- | --- | --- | --- | --- | --- |
| ai-agent-architecture | GAICA local skill registry | installed at .claude/skills/ai-agent-architecture/SKILL.md | use installed | Project implements autonomous AI agent; skill loaded and consulted for all 16 research tracks | Skill loaded in this session; 16 agent research tracks classified | already installed in project .claude/skills/ |
| architecture-discovery | GAICA local skill registry | installed at .claude/skills/architecture-discovery/SKILL.md | use installed | Required for new project architecture discovery flow | Skill loaded; configure.py inventory run; scaffolding catalogue consulted | already installed in project .claude/skills/ |
| agent-runtime-patterns | GAICA local skill registry | installed at .claude/skills/agent-runtime-patterns/SKILL.md | use installed | Runtime patterns track in agent research; deterministic DAG vs ReAct evaluated | Orchestration track classified APPLY deterministic-dag, REJECT react-loop | already installed in project .claude/skills/ |
| agent-tool-protocols | GAICA local skill registry | installed at .claude/skills/agent-tool-protocols/SKILL.md | use installed | Tools/protocols track evaluated; native tool_call selected over MCP/UTCP | tools_protocols track classified APPLY native tool_call; peer_protocols NOT_APPLICABLE | already installed in project .claude/skills/ |
| agent-evaluation-safety | GAICA local skill registry | installed at .claude/skills/agent-evaluation-safety/SKILL.md | use installed | Security and evaluation tracks required for autonomous agent with M365 access | security track APPLY MSAL service principal + least privilege; evaluation track APPLY pytest fixtures | already installed in project .claude/skills/ |
| langchain-python-quickstart | GAICA local skill registry | available at host skill registry | defer | LangChain not selected; native anthropic SDK preferred per KISS principle | Runtime track REJECT LangGraph; native SDK sufficient for linear DAG | not required; defer unless LangGraph adopted |

## Superpowers / specialist evidence


| Skill | Status | Evidence |
| --- | --- | --- |
| brainstorming | not_required | Architecture is well-defined from requirements; no open-ended design space requiring brainstorming. Single-domain extraction pipeline with clear tech choices. |


[Contents](../report.md) · [Previous](002-baseline.md) · [Next](004-selection.md)
