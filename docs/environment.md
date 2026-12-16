# Environment

These are the versions and conditions recorded during implementation on **15 December 2026 UTC**. They describe that test environment, rather than the latest available software.

## Host and runtime

| Component | Recorded value |
|---|---|
| CPU | Intel Core i5-14600K |
| Physical RAM | 34,028,838,912 bytes |
| Host Node.js / npm | 26.13.0 / 11.20.0 |
| Python | 3.12.16; bundled interpreter found after the PATH audit |
| Docker Desktop / engine | 4.97.0 / 29.9.2, Linux engine |
| Docker Compose | 5.6.1 |
| Frontend build Node.js | 24.24.0 |
| Database | PostgreSQL 18.7 / PostGIS 3.7.0 |
| Web server | Nginx 1.30.9, official stable-alpine image pinned by digest |
| Browser | Chromium 160.0.8195.19 |
| Measured renderer | ANGLE SwiftShader Vulkan software, 1440×900 |

The initial workspace was empty, without a Git repository or inherited AGENTS.md. Port 8080 was free. Disk capacity was measured with Node statfs; sandbox CIM queries were denied. See the original [Stage 0 audit](evidence/stage0.json).

Docker's engine pipe was initially absent, and the sandbox could not read the user's Docker configuration. Container checks were blocked at that point. Docker Desktop was later started successfully through authorized execution outside the sandbox, and real container tests passed. No firewall, protection, or execution-policy settings were changed. Workspace-local caches addressed npm/uv/pytest access failures. Subsequent sandbox setup-refresh errors were also handled through authorized execution.

## Locked dependencies

The lockfiles and build configuration are the exact version records: [frontend package](../frontend/package.json), [package lock](../frontend/package-lock.json), [backend package](../backend/pyproject.toml), and [uv lock](../backend/uv.lock).

| Frontend dependency | Version |
|---|---|
| React | 19.3.1 |
| React Three Fiber | 9.8.2 |
| Drei | 10.7.9 |
| Three.js | 0.187.0 |
| Vite | 8.4.3 |
| TypeScript | 5.9.3 |
| TanStack Query | 5.108.7 |
| Zustand | 5.1.0 |
| Playwright | 1.66.0 |

| Backend/build dependency | Version |
|---|---|
| FastAPI | 0.168.1 |
| Pydantic | 2.14.4 |
| SQLAlchemy | 2.1.10 |
| psycopg | 3.3.10 |
| httpx | 0.29.0 |
| uv | 0.13.15 |
| hatchling | 1.33.0 |

Stable TypeScript 5.x was selected because openapi-typescript requires ^5.x and typescript-eslint requires <6.1; the registry's newer 7.x did not satisfy those peers. Host Node 26 was allowed by the specification and compatible engines; the build container remains on Node 24.

Registry responses, peer constraints, and selected versions are in [Stage 0 evidence](evidence/stage0.json) and [selected versions](evidence/selected-versions.json). Full image digests remain in [Compose](../compose.yaml), the Dockerfiles, and audit evidence. Database version output is saved [here](evidence/db-version.txt).

## Verification limits

PowerShell and Git Bash startup both passed. Browser benchmarks used software rendering; the user's hardware GPU performance was not inferred. Local checks retain a non-failing Starlette TestClient deprecation warning for httpx and Vite's warning about the Three bundle exceeding 500 KB. Warnings were not suppressed to create passing results.
