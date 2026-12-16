# Data contract

The same earthquake should mean the same thing in storage, on the globe, and in the detail panel. This contract defines how source fields are interpreted and how uncertainty is preserved.

## Coordinates, time, and missing values

USGS coordinates are `[longitude, latitude, depth_km]`. The third value is depth in kilometres, not altitude in metres. Source epoch timestamps use milliseconds. Database timestamps use `TIMESTAMPTZ`; API instants include `Z`. The interface defaults to Asia/Jakarta (WIB) and can display UTC without changing the underlying instant.

| Source field | Application field | Meaning |
|---|---|---|
| `id` | `event_id` | A nonempty identifier, at most 128 characters |
| `time` | `origin_at` | When the earthquake occurred |
| `updated` | `source_updated_at` | Source timestamp used to order revisions |
| `mag` | `magnitude` | A number or null |
| `magType` | `magnitude_type` | The reported scale; mb, ml, and Mw remain distinct |
| `place/status/type` | Corresponding normalized fields | Nullable source text; new review-status values are accepted |
| `url` | `source_url` | Exposed only for HTTPS earthquake.usgs.gov, without credentials or alternate ports |
| `net/code/ids` | Audit identifiers | Retained for traceability |

Null means unavailable, not zero. Unknown magnitudes are excluded by default. Unknown depths are included in event sets by default but are omitted from depth plots and counted as exclusions.

Negative depth is preserved. Depth outside −100..1000 km, nonfinite numbers such as NaN/infinity, and malformed coordinates are quarantined for inspection. Public JSON remains valid.

## Validating a batch

An invalid response envelope changes no current events. A mixed batch can import valid features while quarantining invalid ones; it is marked partial and cannot establish complete coverage. An empty response creates no synthetic events.

Catalog requests explicitly use `nodata=204`. The metadata count is checked when present. Actual Catalog responses with a limit omitted that field; the validator accounts for this observed behavior.

## Recording revisions

Identity is the dataset plus source event ID. Nearby events are never merged merely because their locations are close.

A canonical hash summarizes origin time, location, depth, magnitude, magnitude scale, place, review status, event type, and deletion state. Response clocks, URLs, JSON key order, and identifier ordering are excluded so they do not create false parameter changes.

| Incoming record | Result |
|---|---|
| Same source timestamp and hash | No new version |
| Newer source timestamp | Becomes current; an unchanged canonical payload is `metadata_only` |
| Older, previously unseen payload | Stored as `out_of_order`; current does not move backward |
| Same timestamp, different hash | Stored as an unresolved conflict; established current is preserved |

Revision counters separate parameter, review-status, and metadata changes. They exclude initial imports, conflicts, and out-of-order observations.

An explicit `properties.status=deleted` can create a deletion record. That provider format was verified from a real global USGS feature; transactional behavior is tested with synthetic data. Disappearance from a rolling feed, HTTP 404, or a timeout does not establish deletion.

## What history and coverage promise

`first_observed_at` is the app's observation or capture time, never the earthquake's origin time. Initial snapshot versions describe what was imported. They do not reconstruct the first public announcement or rapid revisions between polls. Changes outside the time, location, or magnitude scope can be missed, and history across replacement IDs is not reconstructed.

Coverage means that catalog queries for the requested scope completed. It does not measure completeness of physical earthquake detection. Complete intervals merge only within the fixed study scope `[94,-12,142,7]` and historical acquisition minimum M≥3.5. Gaps are returned explicitly. Configuration validates this scope; changing it requires a new dataset/bootstrap implementation.
