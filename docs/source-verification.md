# Source verification

The source was checked from the environments that actually use it. Browser research, host HTTP access, and container access are separate observations; one does not prove another works.

## Recorded checks

All times below are UTC on **15 December 2026**.

| Check | Result and evidence |
|---|---|
| Stage 0 host Node HTTP | HTTP 200 JSON from all_hour, all_day, and the regional last-seven-days Catalog query with limit=3 and nodata=204. [Audit](evidence/stage0.json) records URLs, headers, metadata, SHA-256, and original response references. No credentials were used. |
| Worker httpx on host | Independently verified using the worker client; [report and bodies](evidence/worker-sources/report.json) are retained. |
| Final recorded backend-container check | At 2026-12-15T04:59:26.907Z, all_hour, all_day, and Catalog returned HTTP 200 with valid JSON/schema. Source generation times were 04:59:00Z, 04:58:30Z, and 04:59:26Z respectively. See the [container report](evidence/container-sources/report.json) and its body/hash references. |

These are recorded implementation checks, not a claim about source availability at every later moment.

## How source fields support the product

| Source information | Product use |
|---|---|
| Coordinates | Epicentre location and source depth |
| time | Origin-time replay |
| updated | Revision ordering |
| mag and magType | Magnitude with the reported scale preserved |
| id | Event identity |
| status | Review/deletion information |

Summary feeds do not provide complete historical parameter revisions. Coverage describes successful queries within scope, not complete physical detection.

## Real capture and historical imports

The demo contains 20 features, fetched at 04:08:22.790Z, covering a seven-day origin interval ending at 04:08:17Z. The first main live bootstrap imported 126 events. A later fresh, isolated bootstrap imported 127 as the provider changed. These counts are timestamped observations rather than fixed catalog totals.

Both recorded imports completed their fixed 30-day intervals; trailing gaps in later live queries remain explicit. The provider's `deleted` status was observed using documented `includedeleted=only`. Transactional deletion tests are still labeled synthetic.

## References and acquisition choices

Official references are the [summary format](https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php), [detail format](https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson_detail.php), and [Catalog API](https://earthquake.usgs.gov/fdsnws/event/1/). Catalog `nodata=204` was chosen explicitly from its documented policy.

During acquisition, the Natural Earth page contained a malformed http// download path. The asset was obtained through the verified official linked repository instead, with the alternative URL, version, and hashes recorded. See [Sources](sources.md).
