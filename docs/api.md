# API guide

The API gives the browser access to locally stored records. It is read-only, served through Nginx on the same origin, and never turns a browser request into a USGS fetch.

The [OpenAPI schema](openapi.json) is the authoritative public contract. Frontend types are generated into `frontend/src/api/generated.ts` and checked for drift. Timestamps are ISO8601 instants with `Z`.

## Available routes

| GET route | Purpose |
|---|---|
| `/health/live` | Confirms the API process is alive, without an upstream call |
| `/health/ready` | Checks the database, migration 0001, and active dataset; an old source feed alone does not fail readiness |
| `/api/v1/config` | Returns mode, dataset, study bounds, acquisition scope, capture range, timezone, refresh interval, and event limit |
| `/api/v1/events` | Returns the complete filtered event set, up to the explicit limit |
| `/api/v1/events/{id}` | Returns current details, or an exact optional `version_id` belonging to that event and dataset |
| `/api/v1/events/{id}/versions` | Lists observed versions in descending order; default 100, maximum 500, with a `before_version_id` cursor |
| `/api/v1/source-status` | Separates freshness, quality, and errors; includes source/fetch/import/heartbeat times, bootstrap progress, count, and coverage |

## Filtering events

Start and end are required timestamps with an offset. The interval includes the start, excludes the end, and may span no more than 366 days. A bounding box must stay inside the study area. Minimum magnitude is at least 3.5. Flags control whether unavailable magnitude and depth values are included. Optional depth bounds are inclusive and restricted to −100..1000 km.

The response includes the normalized query with a bounding-box array, a deterministic SHA `snapshot_id`, request-time `generated_at`, complete count, `truncated=false`, coverage intervals and gaps, and public event fields. Raw source features are not sent to the browser.

More than 5,000 matching events returns HTTP 422 with `too_many_events` and the actual count. The API does not silently return a sample. It offers no browser dataset override, arbitrary URL fetch, upload, reset, or backfill endpoint.

## Errors you can handle

The error shape is `{error:{code,message,request_id,details}}`. This is a schema illustration, not a captured response.

| Code | HTTP status |
|---|---|
| `invalid_filter`, `too_many_events` | 422 |
| `not_found` | 404 |
| `database_unavailable`, `dataset_unavailable`, `migration_required` | 503 |
| `internal_error` | 500 |

Messages do not expose database credentials or stack traces. Saved responses and tests are in [Evidence](evidence/).

## Understanding source status

Live status is calculated by the server:

- **unknown:** no validated feed is available.
- **clock_error:** source generation time is more than 120 seconds ahead of the server.
- **stale:** heartbeat age exceeds 180 seconds, validation or generation age exceeds 900 seconds, or no complete import has occurred after 180 seconds of startup.
- **fresh:** validation age is at most 180 seconds and generation age at most 300 seconds, subject to the checks above.
- **delayed:** neither fresh nor stale, with both ages within 900 seconds.

HTTP 304 advances validation only when a complete validated cached body exists. It does not change source generation or complete-import time. Quality and the last error remain separate from freshness. Demo mode always reports **snapshot**, with capture provenance.
