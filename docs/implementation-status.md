# Implementation status

This is the recorded handoff from **15 December 2026 UTC**. Work began in an empty `D:\My Life\Projects\SeismoScope` workspace without inherited AGENTS.md instructions or Git history. The supplied specification was read completely. A standalone local repository was initialized; no remote publication, cloud provisioning, or parent-project edits were performed.

## Completed stages

| Stage | Status | Recorded evidence |
|---|---|---|
| 0 — Audit | passed | [Stage 0](evidence/stage0.json), [selected versions](evidence/selected-versions.json), and [source verification](source-verification.md) record actual source/registry checks. |
| 1 — Foundation and build | passed | Valid package-lock/uv.lock, npm ci and frozen uv container builds, pinned Node 24/Python 3.12 images, and actual Compose startup. |
| 2 — Database and revisions | passed | [Backend tests](evidence/backend-all.xml): repeated migration, duplicates, ordering, conflicts, metadata, rollback, nulls, isolation, roles, and explicit deletion. |
| 3 — Collection and capture | passed | [Container source report](evidence/container-sources/report.json); 20 real demo events; first 30-day live import of 126 events; later fresh bootstrap of 127; original bodies and hashes. |
| 4 — API contract | passed | OpenAPI/type drift checks, consistent query snapshots, spatial/time/null/exact-version tests, and redacted database-unavailable responses. |
| 5 — Visualization and assets | passed | Official Natural Earth provenance/hashes, geometry tests, and actual globe, depth, cross-section, and fallback screenshots. |
| 6 — Interface and replay | passed | Seven browser flows, keyboard/mobile/reduced-motion/axe checks, and an independent [correction-batch verdict](evidence/ui-review-verdict.md). |
| 7 — Modes and operations | passed | PowerShell/Git Bash startup, offline demo, blocked API egress/external browser requests, restart/persistence, and backup restored to a new database. |
| 8 — Checks and measurements | passed | Lint/type checks, backend/PostGIS and frontend tests, browser tests; API p95 314.14 ms; final 33.33/38.46 FPS; live check 306.619 seconds with 6 cycles; scoped resource measurements. |
| 9 — Documentation and portfolio | passed | README, guides, source notices, real screenshots, a real-ID demo script, dependency licenses, and file/secret review. |
| 10 — Handoff | passed | [Acceptance](acceptance.md) and [README](../README.md) provide commands, results, evidence, and verification limits. |

The saved final results are **47 backend tests, 19 frontend tests, and 7 browser tests passed**. Browser checks include console and request failures. This documentation edit does not represent a new execution of those tests.

## Find the implementation

| Area | Location |
|---|---|
| Service setup | `compose.yaml` and overrides |
| Schema | `backend/migrations/schema.sql` |
| Data handling | `backend/src/seismoscope/normalization/source.py`, `repositories/events.py` |
| Collection | `ingestion/http.py`, `ingestion/history.py`, `worker/service.py` under the backend package |
| API and CLI | `api/main.py`, `cli.py` under the backend package |
| Frontend | `frontend/src/app/App.tsx`, `geometry/earth.ts`, and `features/{globe,depth,replay}` |
| Saved demo | `data/demo/manifest.json` |

Exact versions are in [Environment](environment.md) and lockfiles. Runtime imports do not depend on another project.

## Reproduce the recorded work

```
./scripts/start.ps1 -Mode demo
./scripts/start.ps1 -Mode live -Port 8081
./scripts/check.ps1 -Integration -Browser
node scripts/live-smoke.mjs
backend/.venv/Scripts/python.exe scripts/benchmark-api.py
node scripts/benchmark-visual.mjs
./scripts/backup.ps1 -Mode demo
```

Normal application startup needs Docker. Host development checks also need locked dependencies and Playwright Chromium. [Operations](operations.md) explains setup, optional `PLAYWRIGHT_BROWSERS_PATH`, and maintenance. Git Bash startup was also tested.

## Resolved issues and remaining limits

Recorded fixes addressed Docker/sandbox access, cache permissions, a corrupt BuildKit snapshot, Canvas accessibility and intentional context loss, replay pagination, SVG pointer mapping, source copy, slider labels, contrast, initial performance misses, and offline host ingress. No user volumes or shared caches were deleted to recover.

Dynamic Docker DNS fixed Nginx holding a replaced API's old IP. [API recreation](evidence/api-recreate-live.txt) and [proxy recovery](evidence/proxy-recovery.json) verify recovery without restarting web. Both ports were checked again after a session-credit interruption; [handoff state](evidence/handoff-runtime.json) records that check.

The original [UI review](evidence/ui-review.md) is a historical findings record. Its [follow-up verdict](evidence/ui-review-verdict.md) closes the six correction items; it is not a new audit of the entire implementation. Historical failed-run artifacts remain evidence, separate from final successful results.

No blocker remained for local acceptance at handoff. Hosted GitHub Actions, public deployment, and hardware-GPU performance were not claimed. The snapshot contains only initial observed versions, and physical detection or complete revision history is not promised. Resource measurements cover tested project processes, not the whole computer or every future workload; initial dependency-download memory was not measured.

Demo port 8080 and live port 8081 were left available at the recorded handoff. Acceptance-only services were stopped normally with volumes preserved. Check runtime state when returning later; the historical handoff is not a continuous availability guarantee.
