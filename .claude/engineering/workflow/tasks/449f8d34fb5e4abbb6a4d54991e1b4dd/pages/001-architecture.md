# Current and proposed architecture

Page 2 of 28 · [Contents](../report.md) · [Next](002-baseline.md)

## Current architecture (observed / evidence gaps)


```mermaid
flowchart LR
  n_app["No inventoried implementation"]
```

| Component | Evidence / status |
| --- | --- |
| No inventoried implementation | Greenfield evidence mode; initial inventory contained no implementation artifacts. |

## Proposed architecture (not implemented)


```mermaid
flowchart LR
  n_scheduler["APScheduler   batch trigger"]
  n_graph_facade["GraphEmailFacade   MS Graph API wrapper"]
  n_extractor["ExtractionStrategy   Claude tool_use"]
  n_validator["Pydantic DTO   ExtractedEmail"]
  n_repository["SQLiteEmailRepository   persistence"]
  n_watermark["ProcessedEmailCursor   deduplication"]
  n_scheduler -->|"triggers batch"| n_graph_facade
  n_graph_facade -->|"EmailMessage  "| n_extractor
  n_extractor -->|"raw extraction dict"| n_validator
  n_validator -->|"ExtractedEmail"| n_repository
  n_repository -->|"marks processed"| n_watermark
```

| Component | Evidence / status |
| --- | --- |
| APScheduler — batch trigger | decenas/día volume; cron-based batch sufficient |
| GraphEmailFacade — MS Graph API wrapper | msgraph-sdk-python + MSAL service principal |
| ExtractionStrategy — Claude tool_use | anthropic&gt;=0.40 structured output with Pydantic schema |
| Pydantic DTO — ExtractedEmail | type-safe contract between extraction and storage |
| SQLiteEmailRepository — persistence | SQLite sufficient at decenas/día; Repository pattern for testability |
| ProcessedEmailCursor — deduplication | SQLite cursor table tracks processed email IDs |


[Contents](../report.md) · [Next](002-baseline.md)
