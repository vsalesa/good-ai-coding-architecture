# Example: see the gate and rework loop running

Unlike the illustrative agent walkthroughs, this example actually executes the starter validator and the portable JSON lifecycle bridge. It requires Python 3.10+; no LLM, account, API key, app dependencies or native host are required. It creates a temporary fixture and never modifies your project.

From a GAICA checkout:

```bash
python3 tools/demo_quality_gate.py
```

Or with Node/npm:

```bash
npx --package=github:vsalesa/good-ai-coding-architecture -- gaica demo
```

Expected output (verified with the local demo):

```text
Installed GAICA in a disposable fixture (no live model).
Callback start: continue
Gate: BLOCKED — Human architecture/scaffolding approval missing.
Callback pre_tool: deny
Demo-only human approval recorded.
Callback pre_tool: deny
Callback post_tool: rework
Gate: FAIL — WEB-INLINE-EVENT, WEB-INLINE-STYLE, WEB-LITERAL-UI
Callback stop: rework
Callback start: continue
New session restored the unresolved violation.
Callback stop: continue
Gate: PASS
PASS is starter-scope only; no application tests or build were configured.
Disposable fixture removed.
```

### What is being demonstrated?

1. The installer initializes the decision as pending. The check is BLOCKED until real human approval. The demo fabricates an approval **only inside the disposable fixture** to demonstrate the next gate.
2. Before approval, the portable callback denies a proposed direct HTML write.
3. After the fixture approval, the callback still denies a proposal with inline style, inline event handler and a literal button label.
4. An external edit is simulated to demonstrate that direct-write enforcement is not a security boundary. The post-tool callback reports rework; the independent check fails with exact rule identifiers and paths.
5. The stop callback requests rework. A new session receives the unresolved finding rather than assuming it completed.
6. A structural fixture with the offending patterns removed passes. The callback no longer requests rework and independent check returns PASS.

The final structural fixture is not a rendered or behaviourally tested web application. In actual projects, validate resource resolution, events, stylesheet loading, stack-native linting, tests and build. After configuring the host, follow the [native smoke test](../docs/native-smoke-test.md) to prove lifecycle events actually fire in a real agent session.
