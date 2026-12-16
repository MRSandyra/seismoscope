# Local operations

Use the startup scripts for everyday work. They prepare local credentials, build the application, and wait for the database, migration, API, and web service in order.

## Start and stop

| Environment | Demo | Live on a separate port |
|---|---|---|
| PowerShell | `./scripts/start.ps1 -Mode demo` | `./scripts/start.ps1 -Mode live -Port 8081` |
| POSIX shell or Git Bash | `sh scripts/start.sh demo` | `WEB_PORT=8081 sh scripts/start.sh live` |

Open http://127.0.0.1:8080 for demo or http://127.0.0.1:8081 for the live example. Docker Desktop must provide a Linux engine and Docker Compose. Initial downloads and builds need internet access; the saved demo runs offline afterward.

Scripts preserve an existing `.env` and all data volumes. Random hexadecimal passwords are created only if `.env` is absent. PowerShell restores the caller's environment; shell changes stay in the child script. Another process using the chosen port is never stopped to make room.

Stop demo with `docker compose -p seismoscope-demo stop`, or live with `docker compose -p seismoscope-live --profile live stop`. Restart with the same startup script. Do not use `down -v` for normal shutdown: it removes stored volumes. For a clean acceptance setup, choose a new Compose project and an available port, preserving existing data.

Only Nginx publishes a localhost port in the normal configuration. The database and API remain private. API and worker processes run as UID 10001. Configured memory ceilings are database 2 GiB, API 1 GiB, worker 1.5 GiB, web 256 MiB, and migration 512 MiB; the Node build heap is limited to 2048 MiB. Actual measurements are in [Performance](performance.md).

## Run maintenance commands

The backend image includes the CLI. Its help was verified with `docker compose -p seismoscope-demo exec -T api seismoscope --help`.

Before manual `compose run/up` commands for live, set `APP_MODE=live` in that shell: PowerShell `$env:APP_MODE='live'`, or POSIX `export APP_MODE=live`. Set `WEB_PORT=8081` when updating live web alongside demo. Restore prior shell values afterward. Startup scripts handle this automatically; the saved `.env` intentionally defaults to demo. `compose exec` uses the environment already inside its container.

```
docker compose -p seismoscope-live exec -T worker seismoscope verify-sources --output /app/storage/source-verification
docker compose -p seismoscope-live stop worker
docker compose -p seismoscope-live --profile live run --rm --no-deps worker seismoscope ingest-once
docker compose -p seismoscope-live --profile live run --rm --no-deps worker seismoscope backfill --start 2026-12-01T00:00:00Z --end 2026-12-02T00:00:00Z
docker compose -p seismoscope-live --profile live up -d --no-build worker
```

These dates illustrate the required UTC format; they do not claim every example range was tested. Backfill is limited to 366 days and the fixed study scope. Commands that change data share the worker's dataset advisory lock. Stop the worker before those commands; a competing writer fails clearly rather than importing twice.

`capture-demo` requires a new output folder and records scoped daily requests and hashes. `seed-demo` verifies the manifest and files; repeating the same seed adds no events or versions. A changed manifest requires an explicit `--replace-demo` targeting only `demo-v1`. Normal startup never replaces the demo. Real capture used the worker's httpx implementation on the host, with source access independently verified inside the container.

## Retain and back up data

Original responses use gzip files named by content SHA. Default retention is 24 hours or 512 MiB. `maintain-raw` operates only on resolved direct `*.json.gz` children of `STORAGE_ROOT`, skips symlinks, and records expiration. Demo and acceptance evidence are outside retention; database audit records and version features persist.

`./scripts/backup.ps1 -Mode demo` writes a custom-format pg_dump file and a manifest containing SHA256, mode, dataset, and migration inside `backups/`.

Restore into a new database. The [acceptance backup](evidence/backups/) was restored to `seismoscope_restore` on the isolated test server using `pg_restore --no-owner --no-privileges`. [Checks](evidence/restore-check.txt) confirmed event count, version count, and migration without overwriting demo or live. Keep `.env` separately and securely; database dumps omit role passwords. Backup manifests identify migration 0001 and source dataset; the source capture manifest also remains in the database.

## Troubleshooting from actual runs

| Symptom | What resolved it |
|---|---|
| Docker engine pipe absent or access denied in the sandbox | Start Docker Desktop and use authorized execution with engine access. No firewall or protection changes were needed. |
| npm, uv, or pytest cache access denied | Use workspace-local cache/temp paths. `npm.cmd` avoids the PowerShell launcher policy; no system policy change was needed. |
| BuildKit reports a missing active snapshot | Rebuild project images with `docker compose build --no-cache api web`. Shared caches were not deleted. Startup builds the shared backend once, then uses `up --no-build`. |
| Port already used | Set `-Port` or `WEB_PORT`; the scripts do not stop another process. |
| API returns 503 | Check database, migration, and dataset readiness. An old USGS feed alone does not make cached data unavailable. |
| Saved-file hash differs after checkout | Follow the repository byte-preserving rules for hashed GeoJSON/HTML/images/dumps and the hashed status file. Text JSON uses LF; PowerShell has an explicit CRLF rule. |
| Live coverage has a trailing gap | The query extends beyond the latest completed catalog interval. The gap is reported explicitly. |
| Proxy fails after replacing the API | The final Nginx configuration uses Docker DNS 127.0.0.11 with 5-second validity. [Recovery evidence](evidence/proxy-recovery.json) verifies API replacement without restarting web. Browser input cannot choose the upstream host. |
| Manual live recreation selects demo | Retain `APP_MODE=live`. A test without it correctly failed readiness; [the corrected run](evidence/api-recreate-live.txt) restored it. |

## Run the checks

Use `./scripts/check.ps1 -Integration -Browser` after installing host development dependencies and Playwright Chromium. The Linux equivalent is `sh scripts/check.sh --integration --browser`.

Normal unit, integration, and browser tests use the saved public capture and labeled synthetic fixtures. Source verification and live smoke checks need USGS access. Database tests modify only the isolated `seismoscope-test` project at 127.0.0.1:55432.

GitHub Actions pins official action commits and runs locked installs, Compose demo, PostGIS integration, OpenAPI/type drift checks, and the browser suite. Recorded evidence comes from equivalent local runs; a hosted CI run has not been claimed.
