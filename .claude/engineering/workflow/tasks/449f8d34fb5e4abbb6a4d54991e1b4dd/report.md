<!-- GAICA-PREIMPLEMENTATION-REPORT v1 -->
# Email Extraction Agent — M365 Outlook to SQLite

**Status: PROPOSED — human approval required before implementation.**

Mode: greenfield | Architecture: Layered / N-Tier modular monolith: scheduler layer (APScheduler) → email_source layer (GraphEmailFacade + MSAL auth) → extraction layer (ExtractionStrategy + Claude tool_use) → validation layer (Pydantic ExtractedEmail DTO) → storage layer (EmailRepository + SQLiteEmailRepository). All external dependencies isolated behind typed Protocol adapters for testability. | Scaffold: uv init email-extraction-agent --lib; creates pyproject.toml, src/email_extraction_agent/, tests/

Goal: Autonomous Python agent that reads unread emails from a Microsoft 365 Outlook mailbox via MS Graph API, extracts structured fields (sender, date, subject, body summary, amounts, references) using Claude tool_use, validates the extraction with Pydantic, persists results to a local SQLite database, and marks emails as processed. Runs on a configurable batch schedule (APScheduler). No human review step.

## Executive summary

| Measure | Value |
| --- | --- |
| Candidate decisions and structured arguments | 50/50 |
| Candidates with original file anchors | 0 |
| Original file citations | 0 |
| Planned implementation slices | 6 |
| Scanned source files before | 0 |
| Effective blocking findings before | 0 |
| Report pages (including this index) | 28 |

**Disposition of all researched options**

```text
APPLY                          ████████████████████████ 23
DEFER                          █ 1
EVALUATE                       █████████ 9
NOT_APPLICABLE                 ███████ 7
REJECT                         ██████████ 10
```

| Category | Count |
| --- | --- |
| APPLY | 23 |
| DEFER | 1 |
| EVALUATE | 9 |
| NOT_APPLICABLE | 7 |
| REJECT | 10 |

## Read the dossier

- [Current and proposed architecture](pages/001-architecture.md)
- [Measured baseline and audit](pages/002-baseline.md)
- [Skills, discovery and specialist evidence](pages/003-discovery.md)
- [Architecture choices and constraints](pages/004-selection.md)
- [Tooling and implementation sequence](pages/005-execution.md)
- [Behavior contracts, verification and human review](pages/006-validation.md)
- [Decision policy and delegation summary](pages/007-decision-policy.md)
- [Human decision questions — part 1](pages/008-decision-questions.md)
- [Human decision questions — part 2](pages/009-decision-questions.md)
- [Human decision questions — part 3](pages/010-decision-questions.md)
- [Human decision questions — part 4](pages/011-decision-questions.md)
- [Human decision questions — part 5](pages/012-decision-questions.md)
- [Human decision questions — part 6](pages/013-decision-questions.md)
- [Human decision questions — part 7](pages/014-decision-questions.md)
- [Human decision questions — part 8](pages/015-decision-questions.md)
- [Progressive automation and persistence backlog](pages/016-automation-backlog.md)
- [Candidate research directory](pages/017-candidate-directory.md)

The research directory links to all 10 candidate pages, grouped by family (at most 8 options per page). Each page displays a decision alongside its argument and file receipts.

## Approval

Review the entire linked dossier, including candidate evidence and the executable plan. The sealed bundle pins every page by SHA-256. Missing, added or altered pages invalidate approval. No generator, source edit or implementation may start on the basis of this index alone.
