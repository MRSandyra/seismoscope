# A 60–90 second demo

Give viewers a path from a location on the globe to the evidence behind it. Use the saved snapshot so the same records remain available each time.

The demo contains **20 real USGS records**, captured at **2026-12-15T04:08:22.790Z**. Its origin-time interval starts at 2026-12-08T04:08:17Z and ends at 2026-12-15T04:08:17Z, excluding the end. WIB changes the displayed time, not the instant.

## The walkthrough

| Time | Action | What to explain |
|---|---|---|
| 0–15 s | Open demo, point to the Snapshot badge, rotate the globe, then use **Fokus wilayah** (Focus region). | The study area is Indonesia and its surroundings, including neighboring countries. Historical acquisition starts at M3.5. This is an exploration and learning tool. |
| 15–30 s | Select **us7000u642**, 31 km NNW of Bima, Indonesia: M4.6 mb, depth 10 km. Compare **us6000uh77**, 268 km SSE of Tabiauan, Philippines: M5.3 mb, depth 544.101 km. | Color represents depth. The reported magnitude scale is retained; values are not automatically labeled Mw. |
| 30–45 s | Open **Kedalaman** (Depth). The default A[105,−6]→B[115,−10] corridor, with half-width 150 km, includes **us6000uhb3**, depth 64.449 km. Select its cross-section point and set 3D vertical exaggeration to ×2. | Selection connects the views, details, and list. The local spherical projection and separate 2D scale are labeled. The transect is not a fault or a geological layer. |
| 45–60 s | Use **Putar** (Play), choose 24 hours per second, **Jeda** (Pause), and scrub the timeline. | This is origin-time order with frozen snapshot parameters, not a reconstruction of historical public knowledge. Detail selection keeps the snapshot version. |
| 60–75 s | Open version history, then source status. | This capture has initial imports and zero observed revisions. The app does not invent earlier history. Point out capture, feed, fetch, and coverage information. |
| 75–90 s | Show **Peta 2D** (2D map), the keyboard-accessible list, and the WIB/UTC switch. | Timezone changes only presentation. Direct reviewers to acceptance and performance evidence. Live mode is separate on port 8081 and was tested with a real worker/database; the demo remains frozen. |

## Screenshot guide

All images come from the built application, not generated mockups.

| Screenshot | What it records |
|---|---|
| [Overview](evidence/screenshots/overview-1440.png) | Real demo snapshot |
| [Depth](evidence/screenshots/depth-1440.png) | Actual 3D depth volume and SVG cross-section |
| [Source status](evidence/screenshots/source-status.png) | Demo capture/source information |
| [Mobile fallback](evidence/screenshots/mobile-fallback-390.png) | Demo at 390 px with WebGL deliberately unavailable |
| [Stale state](evidence/screenshots/stale-synthetic-1280.png) | Synthetic route-fixture status, not an actual upstream outage or invented earthquake |

## Portfolio description

> SeismoScope connects a globe, depth volume, and transect cross-section to make recorded USGS earthquakes easier to explore. Its Python/PostGIS pipeline tracks source evidence, import coverage, quarantined records, and revisions the app actually observed. A real saved demo runs locally without external API access, with tests, measurement results, and data limits available for review.
