# Design and engineering decisions

These short architecture decision records explain the choices behind the implementation. They preserve both the decision and the evidence that shaped it.

| ID | Decision | Reason and evidence |
|---|---|---|
| ADR-001 | Keep a standalone, USGS-only project with study bounds [94,-12,142,7] and historical acquisition minimum M3.5. | Follow the adopted scope without adding unrelated data sources or features. |
| ADR-002 | Use PostgreSQL/PostGIS as the only application database. | The initial Docker outage blocked database verification, so independent checks continued without substituting SQLite. Docker was later available and real PostGIS tests passed. |
| ADR-003 | Use stable TypeScript 5.x and Node 24 in the build image; allow the compatible Node 26 host. | Registry evidence showed newer TypeScript 7.x did not satisfy the generated-client and lint peer requirements. |
| ADR-004 | Use only captured USGS records in demo mode. Freeze their parameters during replay. | Replay shows earthquake origin order using snapshot parameters; it does not reconstruct what the public knew at each historical moment. |
| ADR-005 | Build the specified interface directly in code. | Product, theme, and flow decisions were already explicit in the adopted brief; routine implementation did not require another design interview. |
| ADR-006 | Keep the installed Compose 5.6.1 with compatible declarative configuration. | Actual startup verified the required health and completed-service dependencies. Record the real version rather than install a second CLI solely for its version name. |
| ADR-007 | Add a bounded four-entry response-byte cache. | A measured p95 failure led to this change. Every request checks the committed dataset import fingerprint; the database remains authoritative. Invalidation and exact-version tests pass, without Redis. |
| ADR-008 | Put offline API/database on an internal bridge, with a separate web ingress bridge. | Docker Desktop did not expose the port from an internal-only network. Tests deny external browser requests and prove API internet access is blocked; Nginx serves local assets and proxies the internal API. |

See [Architecture](architecture.md), [Performance](performance.md), and [Operations](operations.md) for the resulting behavior and practical limits.
