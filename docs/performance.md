# Measured performance

The targets below were measured against saved or synthetic workloads. The results describe the recorded machine and test conditions; the raw evidence remains available for inspection.

## Test environment

Windows, Intel Core i5-14600K, and 34,028,838,912 bytes of physical RAM (31.69 GiB). The host used Node 26.13.0 and Python 3.12.16, with Docker Desktop 4.97.0 and engine 29.9.2. The frontend build container used Node 24.24.0.

Visual tests used Chrome Headless 160.0.8195.19 at 1440×900 with **ANGLE SwiftShader software rendering, Vulkan 1.3.0**. They do not measure the user's hardware GPU.

## Results at a glance

The API's p95 is the recorded 95th-percentile request duration; the median is the middle result. FPS measures rendered frames per second.

| Workload | Recorded result | Target and evidence |
|---|---|---|
| API: 50,000 synthetic database rows; 5,000 returned; 20 warmups; 10 concurrent readers; 100 requests | p95 314.14 ms; median 254.90 ms | ≤500 ms met; [raw timings](evidence/benchmark-api.json) |
| Globe replay: 5,000 synthetic events for 30 seconds | Median actual render rate 33.33 FPS; 0 long tasks over 50 ms | ≥30 FPS met; [globe results](evidence/benchmark-visual-globe.json) |
| Depth replay: 5,000 synthetic events for 30 seconds | Median actual render rate 38.46 FPS; 0 long tasks over 50 ms | ≥30 FPS met; [depth results](evidence/benchmark-visual-depth.json) |
| Live smoke check | 306.619 seconds; 18 status/resource samples; 6 feed cycles inside the window, 7 including the earlier log; 126 current events | ≥5 minutes and 3 cycles met; [samples](evidence/live-smoke.json), [worker log](evidence/live-worker.jsonl) |
| Container memory sampled during smoke | Maximum 796,393,472 bytes, about 759.5 MiB, across running SeismoScope containers | Observed samples; [summary](evidence/summary.json) |
| Fresh 30-day bootstrap memory peaks | Database 259,080,192 + API 109,989,888 + worker 93,405,184 = 462,475,264 bytes | Sum of individual peaks gives a conservative combined bound; [cgroup measurements](evidence/bootstrap-memory.json) |
| Frontend build maximum process RSS | 562,760 KiB, about 549.6 MiB | Linux `/usr/bin/time -v`, exit 0; [build measurement](evidence/build-memory.txt) |
| Sum of browser process peak RSS | Globe 561,623,040 bytes; depth 608,673,792 bytes | Includes initialization and replay; visual result files above |

RSS is resident process memory. Cgroup measurements describe container memory. Neither is a measurement of every process on the computer.

## What improved the API result

The synthetic benchmark ran host Uvicorn against an isolated PostGIS test database, leaving demo/live volumes untouched. The query returned exactly 5,000 records without sampling.

The initial p95 was **2113.03 ms**, which missed the target. Repeated decoding and serialization of identical event sets contributed to the cost. A bounded four-query response-byte cache, checked against the committed dataset import fingerprint, reduced the repeated-reader workload to the result above. Cache invalidation and exact-version behavior are tested. The [failed baseline](evidence/benchmark-api-before.json) is retained.

This warmed, repeated-query result does not establish the latency of every cold or distinct query.

## What improved visual replay

The route fixtures are labeled SYNTHETIC BENCHMARK ONLY and do not change production datasets. All 5,000 events lie inside the default transect, with depths from 0..699 km.

Accepted FPS uses actual `drawElementsInstanced` intervals. An earlier requestAnimationFrame-only measurement is retained as diagnostic history, not accepted render evidence. Initial actual rendering at 12–14 FPS missed the target.

Improvements included cached Intl formatters, binary-search replay prefixes, stable instance buffers, stable SVG nodes, explicit list pagination, and fewer sphere segments. The render loop runs during playback and stops on pause, hidden document, or unmount. There are no per-marker React state updates each frame.

Buffer counts stayed 12→12 for the globe and 14→14 for depth, including five additional scrubs/replays. JavaScript heap changed 19.73→28.23 MB and 28.29→33.32 MB in the final 30-second samples. These observations do not prove zero long-term memory growth.

## Resource budget and limits

Configured ceilings are database 2 GiB, API 1 GiB, worker 1.5 GiB, web 256 MiB, migration 512 MiB, and Node heap 2 GiB. Fresh-bootstrap cgroup peaks, build RSS, browser process peaks, and smoke samples put the measured scenarios below the 12 GB engineering budget.

This is not a cap on the entire computer or a guarantee for every future dataset and concurrent workload. Initial dependency-download memory and hardware-GPU testing remain `not_run`.

The fresh bootstrap used a new private project, completed 127 actual events, and was stopped afterward. The main live worker was paused during that test to keep upstream acquisition single, then resumed.

## Reproduce the workloads

- `scripts/benchmark-api.py` targets only the isolated test database on port 55432.
- `scripts/benchmark-visual.mjs` uses a synthetic route override and `PLAYWRIGHT_BROWSERS_PATH`; set `VISUAL_VIEW=depth` for depth.
- `scripts/live-smoke.mjs` observes live mode on port 8081 for at least 305 seconds.

Raw evidence retains source generation, import, heartbeat, and duplicate information. Download/build times are kept separate from API latency and warm startup. See [Operations](operations.md) for setup and [the summary](evidence/summary.json) for machine-readable results.
