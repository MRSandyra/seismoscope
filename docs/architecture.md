# Architecture

SeismoScope keeps collection and exploration separate. A background worker imports USGS records; the web app lets people explore the records already stored locally. Moving the globe or changing a filter never starts a USGS request.

## From source to screen

`USGS → HTTP worker → Validation → PostgreSQL/PostGIS and raw storage → FastAPI → Nginx → React`

PostgreSQL 18 with PostGIS 3.7 stores locations, current records, observed versions, and import history. Original responses are compressed with gzip and named by their content hash. FastAPI provides a read-only API, while Nginx serves the frontend and forwards API requests.

This scope needs one worker and one database. It does not require another queue, cache service, workflow orchestrator, or machine-learning service.

## Starting in the right order

Docker Compose waits for the database to become healthy, then runs the one-time migration service. The API starts after migration succeeds, and the web service waits for API readiness.

The worker runs separately under the live profile; Uvicorn never starts it. Demo and live mode have separate Compose projects, storage volumes, dataset keys, and configuration. The server chooses the active dataset.

Database access is split by responsibility: the API can read, the worker can change data and use sequences, the migrator can change the schema, and the administrator handles initialization and operations.

## Collecting records without competing writers

The worker holds a PostgreSQL session advisory lock: a database lock that identifies the process allowed to change one dataset. Import, backfill, seed, and retention commands use the same lock and fail promptly if another process owns it. Stop the worker normally before running those commands, then restart it.

One reusable httpx client makes one upstream request at a time. The daily feed has priority every 60 seconds. The initial import covers a fixed 30-day interval in daily chunks. A response containing 1,000 features is treated as potentially incomplete and split into smaller intervals, down to one second. Remaining overflow is reported explicitly.

Intervals include their start and exclude their end. Only successful work advances coverage or reconciliation watermarks—the saved timestamps used to resume checks. Hourly revision checks overlap the previous watermark by 10 minutes; a full regional check runs daily. Missed schedules become one next job rather than an expanding queue. SIGTERM requests a graceful stop.

## Keeping reads and revisions consistent

Each import transaction records its audit information, quarantined features, current/version changes, and coverage together. Foreign keys prevent a current record from pointing to another event's version or another dataset. Event counts and rows are read from the same repeatable-read database snapshot.

The API caches response bytes for at most four event queries. Its key includes the dataset, manifest, normalized query, and committed import fingerprint: run count and latest completion time. Every request checks that fingerprint in a consistent database snapshot. New import transactions invalidate affected cached responses, including changes to conflicts or coverage. The response's `generated_at` remains the request time. See the measured effect in [Performance](performance.md).

## Keeping replay stable

TanStack Query holds server data; Zustand holds selection and timezone state. Replay makes a deep copy of the returned events and version IDs. As time advances, the renderer changes the visible prefix of this ordered set rather than rebuilding marker geometry.

The depth cross-section keeps a stable set of SVG circles and changes visibility as events cross the replay time. Reference assets are bundled locally. If WebGL fails, the coordinate map and event list remain available.
