# SeismoScope
<!-- impeccable:product-schema 1 -->
## Platform
web
## Stack
React 19, TypeScript strict, Vite, Three.js/Fiber 9, FastAPI, PostgreSQL 18/PostGIS 3.7. Confirmed by the implementation specification.
## Users
Portfolio reviewers, students, and people exploring the USGS earthquake catalog.
## Product Purpose
Explore recorded earthquakes by time, location and depth; inspect the application’s observed parameter revisions in a 60–90 second demonstration.
## Capabilities and Constraints
Indonesia and surroundings bbox [94,-12,142,7], acquisition M≥3.5; globe, transect depth, deterministic replay, read-only API, local real snapshot, accessible 2D alternative. No prediction or safety decisions. Data, synthetic tests, and live acquisition stay distinct.
## Operating Context
Local Windows/PowerShell and Docker Compose, portable standalone repository. Indonesian UI; UTC storage, WIB display default.
## Brand Commitments
SeismoScope. “Jelajahi gempa berdasarkan waktu, lokasi, dan kedalaman.” Dark theme and depth colors are pinned by the specification.
## Evidence on Hand
Actual source responses and dependency metadata under docs/evidence. No observed historical revisions have yet been captured.
## Product Principles
Preserve source meaning; expose provenance and uncertainty; freeze replay versions; make keyboard exploration complete.
## Accessibility & Inclusion
390 px mobile, keyboard, visible focus, reduced motion, WebGL fallback, WCAG AA contrast.
