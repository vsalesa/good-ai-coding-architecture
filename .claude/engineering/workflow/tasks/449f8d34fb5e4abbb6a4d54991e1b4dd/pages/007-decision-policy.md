# Decision policy and delegation summary

Page 8 of 28 · [Contents](../report.md) · [Previous](006-validation.md) · [Next](008-decision-questions.md)

## Decision ownership policy

**Mode: critical** — 62 explicit human decisions; 75 delegated proposals.

Delegation authorizes a design recommendation, not execution; exact sealed human approval is still required.
The complete ledger, including every delegated proposal and its evidence, is in bundle.json.

| Category | Effective decision | Non-delegable reason |
| --- | --- | --- |
| architecture | ask |  |
| candidate | delegate |  |
| constraints | ask |  |
| contract | ask |  |
| critical_candidate | ask |  |
| execution_definition | ask | Exact executable commands/checks must be human-reviewed. |
| external_install | ask | New provisioning or external skill installation needs human review. |
| high_risk | ask | High-risk changes must be reviewed. |
| low_risk | delegate |  |
| medium_risk | ask |  |
| migration | ask | Migration changes require explicit review. |
| pattern | delegate |  |
| persistence | ask |  |
| research | delegate |  |
| scaffold | ask |  |
| scope | ask |  |
| security_candidate | ask | Selected security and oversight mechanisms must be reviewed. |
| sensitive_impact | ask | Declared security, data, cost or other sensitive effects require review. |
| skill_choice | delegate |  |
| target | delegate |  |
| tool_selection | ask |  |
| unknown_impact | ask | Missing or uncertain impact classification requires review. |
| unknowns | ask |  |

## Required human questions

Review the following pages and acknowledge each required decision ID. A rejection requires revising the plan and resealing.
Human review acknowledges the exact proposal, not merely the category or its label.


[Contents](../report.md) · [Previous](006-validation.md) · [Next](008-decision-questions.md)
