# GAICA user messages: plain-language catalogue (design, not implemented)

Rule: write for someone who has never heard of GAICA. Say what is happening, why it matters, what the person
should do, and which option is recommended. Offer buttons, never files to edit. No phase names, hashes or
command names in the text the person reads; those go to an agent-side log.

Each entry: **situation** (internal trigger) -> message -> buttons (first = recommended).

| # | Situation (internal) | Message | Buttons |
|---|---|---|---|
| 1 | `init` done, DISCOVERY | "I'm getting your project ready. First I check which design ideas and tools could help. You don't need to do anything yet." | none |
| 2 | mode proposed (`confirm-mode`) | "Is this a brand-new project, or do you want to change code that already exists? I can see {n} Python files here, so I suggest: existing project." | Existing project / New project |
| 3 | facets (`confirm-facets`) | "A few quick questions so I don't waste time on things you don't need. Will the project have: a user interface? a database? a web/network API? background or event processing? several separate services?" | Yes / No per item (multi-select) |
| 4 | plan ready, awaiting approval | "The plan is ready and I will not change anything until you approve it. In short: I will create {n} files and {m} tests. Anything risky: {list or 'nothing'}." | Approve / Change something / Cancel |
| 5 | final seal approval | "Last check before I start. You are approving the plan exactly as shown. If anything differs from this, I stop and ask you again." | Approve / Not yet |
| 6 | slice verified | "Step {k} of {n} done and checked: {one-line result}." | none |
| 7 | blocked: out-of-scope files | "I stopped because {files} changed but were not in the plan. This happens when something new is created or edited that you did not approve." | Add them to the plan (recommended if yours) / Remove the changes / Go back to the last good point |
| 8 | blocked: test evidence missing | "The tests ran but did not report which cases passed, so I can't prove the plan was followed." | Use the standard test runner (recommended) / Show me the problem |
| 9 | restart requested past approval | "Starting over would throw away the approved plan and finished steps. Do you really want that?" | Keep going / Start over |
| 10 | task complete | "All done. {n} steps finished, {m} tests passing. Nothing is left waiting for you." | none |

## Principles to apply when implementing
- One question per message; the recommended option first, with the reason in one sentence.
- Numbers come from the controller (`status --summary`), never from the model's own wording.
- The same event produces the same text every time (templates), so it can be tested.
- Technical detail stays one click away ("Show details") and is always logged for the agent.
- Language follows the user's language setting; English is the default for reusable artifacts.

## Implementation notes (for later)
- Add a `message` field next to each `rows` entry in `status --summary` (templated, parameterized) and keep the current fields for tools.
- Test: for each situation, a fixture state yields exactly the expected text and button set.
- Depends on the one-click approval and wizard work; the catalogue can ship first as docs.
