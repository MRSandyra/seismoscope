# Explore the documentation

Start with the question you want to answer. These guides explain how to run SeismoScope, understand its records, and inspect the evidence behind its behavior.

| Your question | Read next |
|---|---|
| How do I try the app? | [Project README](../README.md), then [Operations](operations.md) |
| What should I show in a short demo? | [60–90 second walkthrough](demo-script.md) |
| How does data reach the screen? | [Architecture](architecture.md) |
| What do the fields and revisions mean? | [Data contract](data-contract.md) |
| How are location and depth drawn? | [Coordinate system](coordinate-system.md) |
| What can the browser request? | [API guide](api.md) and [generated OpenAPI schema](openapi.json) |
| Which versions and decisions were used? | [Environment](environment.md) and [Decisions](decisions.md) |
| Where did the data and coastline come from? | [Source verification](source-verification.md) and [Sources](sources.md) |
| What passed, and under which conditions? | [Acceptance matrix](acceptance.md), [Performance](performance.md), and [Implementation status](implementation-status.md) |

## Reading the evidence

[Evidence](evidence/) contains original responses, logs, test reports, measurements, and screenshots. These records retain their original bytes and language. The OpenAPI schema is generated from the application and is kept in sync with its code rather than rewritten as prose.

Saved results describe the recorded runs, not newly executed tests or continuous live availability. Synthetic fixtures are identified separately from real USGS records. The initial [UI findings](evidence/ui-review.md) and later [correction verdict](evidence/ui-review-verdict.md) are both retained so the review history remains visible.

The prose guides use English. Indonesian control names appear where they help you find the matching button in the current interface, with English explanations alongside them.
