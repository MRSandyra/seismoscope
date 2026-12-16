# SeismoScope

**Explore earthquakes beyond the map.**

Where did an earthquake happen? How deep did it begin? What changed when its details were revised? SeismoScope brings these questions into one interactive workspace, connecting a 3D globe, views beneath the surface, and a replay of recorded events.

Start with a location, follow an event, and explore the data behind it. Every selection connects the map, depth views, event list, and source details.

![SeismoScope running with the real USGS demo snapshot](docs/evidence/screenshots/overview-1440.png)

## What you can explore

- **See the bigger picture.** Rotate the globe and select earthquake locations across Indonesia and the surrounding region.
- **Look beneath the surface.** Compare earthquake depths in a 3D view and a cross-section along a line you choose.
- **Replay the sequence.** Play, pause, change speed, or move through time. Replay keeps a fixed copy of the selected records and their versions so the details stay consistent.
- **Follow the evidence.** Inspect source timestamps, review status, and the revisions actually observed by the app.
- **Choose how you explore.** Use filters, keyboard controls, a mobile layout, or the 2D alternative when 3D rendering is unavailable.

The interface is in Indonesian, with a choice of UTC or Western Indonesian Time (WIB).

## Try it locally

Install **Docker Desktop with the Linux engine and Docker Compose**, then run these commands from the project folder in PowerShell:

```powershell
# Explore the saved demo
./scripts/start.ps1 -Mode demo
# Open http://127.0.0.1:8080

# Import and follow current USGS records
./scripts/start.ps1 -Mode live -Port 8081
# Open http://127.0.0.1:8081
```

For a POSIX shell or Git Bash:

```sh
sh scripts/start.sh demo
WEB_PORT=8081 sh scripts/start.sh live
```

The startup scripts create local credentials when needed, build the application, and wait for its services to be ready. Existing settings and stored data are preserved. The first download and build require internet access; the saved demo then runs with local data and assets.

Demo and live mode keep separate datasets and storage. Live mode begins by importing the previous 30 days, then checks the daily USGS feed every 60 seconds and periodically checks for revisions. Browser interactions use records already imported into the app.

For normal shutdown, use the commands in [Operations](docs/operations.md). Avoid `docker compose down -v`, which removes stored volumes.

## A one-minute tour

1. Select an earthquake on the globe or in the list to see its magnitude, depth, location, and source information.
2. Open **Kedalaman** (Depth), choose a line across the region, and select a point in the cross-section. The detail panel follows your selection.
3. Press **Putar** (Play), pause the replay, and move the time slider to explore the sequence.
4. Open the version history and source-status panel to understand when the records were captured, checked, and updated.

The [60–90 second demo guide](docs/demo-script.md) includes real event IDs and specific observations to look for.

## Real data, with a clear starting point

The included demo contains **20 real USGS earthquake records**, captured on **15 December 2026 at 04:08:22.790 UTC**. It is a saved snapshot, so you can revisit the same events without depending on a changing feed.

The study area spans **94°E–142°E and 12°S–7°N**, covering Indonesia and parts of neighboring countries. Historical imports start at magnitude **3.5**. This threshold defines the project's scope; it does not guarantee that every earthquake in the region was detected.

Capture times, original request details, and file checksums are recorded in the [demo manifest](data/demo/manifest.json). Checksums let the app verify that the saved files match the recorded capture.

## From source to screen

```text
USGS → Background import → Validation and storage → Read-only API → Interactive views
```

A separate background process collects and checks the records. PostgreSQL with PostGIS stores their locations and observed versions, while FastAPI provides the data used by the React and Three.js interface.

Repeated imports avoid duplicate records, older updates do not replace newer details, and conflicting updates are kept for review. Import logs and source-response checksums make the journey from source to screen traceable.

For a closer technical look, read the [architecture](docs/architecture.md), [data contract](docs/data-contract.md), [API guide](docs/api.md), and [coordinate-system notes](docs/coordinate-system.md).

## Built to be checked

The recorded local test runs passed **47 backend tests, 19 frontend tests, and 7 end-to-end browser tests**. They cover data handling, database behavior, replay, selection, keyboard access, mobile layouts, and accessibility checks. The offline demo was also tested with external browser requests blocked and internet access disabled for its API.

Performance measurements include a database with 50,000 synthetic records and visual replay with 5,000 events. Synthetic test data stays separate from the real demo. The [acceptance matrix](docs/acceptance.md), [performance report](docs/performance.md), and [evidence summary](docs/evidence/summary.json) document the results and measurement limits.

To run the full local checks after installing development dependencies and Playwright Chromium:

```powershell
./scripts/check.ps1 -Integration -Browser
```

Development checks require a compatible Node.js version, Python 3.12, and uv. Install the locked dependencies with `npm ci --prefix frontend` and `uv sync --frozen --project backend`. The regular application startup uses Docker. A GitHub Actions workflow is included; the results cited here come from local runs.

## Understanding the limits

SeismoScope is an exploration and learning tool. It does not predict earthquakes or provide safety advice.

USGS records can be revised, assigned different IDs, or deleted. The app's history shows only versions it actually observed. A completed import means the requested time and area were checked; it does not establish that every physical earthquake is known. Visual benchmarks used the SwiftShader software renderer, so their results do not describe the performance of your graphics hardware.

For practical details, see [Operations](docs/operations.md) for startup, shutdown, historical imports, backups, and troubleshooting; [Environment](docs/environment.md) for exact software versions; and [Implementation status](docs/implementation-status.md) for completed work and verification limits.

Original project code is licensed under **MIT**. Data and dependencies retain their own terms; see [Third-party notices](THIRD_PARTY_NOTICES.md) and [Sources](docs/sources.md). All runtime assets are bundled locally. No account, API key, external font service, or paid service is required.
