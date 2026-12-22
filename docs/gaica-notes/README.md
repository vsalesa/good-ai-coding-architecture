# GAICA working notes (Claude project threads, 2026-12-18/19)

Everything below was produced in Claude project threads and is stored here so it survives a return to chat.
`HANDOFF.md` (branch `fix/gaica-testing-enforcement`) remains the source of truth for priorities; nothing here changes it.

## Index
- `diagramas/` (PNG + SVG, Spanish): flow of phases by who decides (controller / LLM / human), who orders plan steps,
  LLM-GAICA exchanges, failure points from non-determinism, deterministic "funnel" map, real cases (GAICA-001, P4, P5),
  and a 5-sheet chronological sequence from a real controller run (`gaica-secuencia-*`).
- `notes/gaica/`: P5 fixes plan, recovery plan, block coverage, user-message catalogue (previously only in the Claude project folder).
- `notes/p3/`, `notes/p4/`, `notes/parked/`: P3 baselines/test-gap review, P4 repeat guide + metrics script, parked patch.
- `sim/make_plan.py`: helper used to build the plan for the sandbox run behind the sequence diagrams (wordcount, greenfield, temp copy of c74990e).

## Issues opened from these threads
#33 LLM-facing outputs short / pre-rendered; #34 every block returns expected value + exit command; #35 non-determinism map, plan funnel gap, who orders steps.
Already tracked elsewhere: #17 backlog, #31 MCP service, #26 greenfield trial contracts; complexity meter and Recovery are in `HANDOFF.md`.

## Caveats
Sequence diagrams: human clicks were simulated by arming the approval token the way the hook does; the hook context in sheet 1 was captured at COMPLETE.
Sizes (24 KB `init`, etc.) were measured in that sandbox; the proposed compact formats are unmeasured proposals.

## Update: version 8ce3b9a
`diagramas/gaica-v2-*`: the same real run repeated on 8ce3b9a (init -65%, blocks with `expected`/`fix_command`, `help <command>`, `status.dont`). Raw outputs: `sim/outputs-8ce3b9a/`. Human clicks simulated as before. Finding: blocks grew +89% and 3 of the 6 tested say "no specific value" while repeating the `doctor` pointer of `if_stuck`.
