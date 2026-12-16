# Sources and provenance

Every displayed record and bundled reference asset should have a traceable origin. USGS is the only dynamic source; Natural Earth supplies the static coastline.

## Earthquake records: USGS

The operational summary feed is all_day; all_hour is used for smoke checks. Regional Catalog queries use bounding box [94,-12,142,7], event type earthquake, and historical acquisition minimum M≥3.5.

The [host worker report](evidence/worker-sources/report.json) and [container report](evidence/container-sources/report.json) retain actual HTTP statuses, public headers, generation/fetch times, hashes, and original response references. No API key or browser credential was used.

- [GeoJSON summary](https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php)
- [GeoJSON detail](https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson_detail.php)
- [Catalog API, including nodata and deletion semantics](https://earthquake.usgs.gov/fdsnws/event/1/)
- [Feed Life Cycle Policy](https://earthquake.usgs.gov/earthquakes/feed/policy.php), discovered from the summary documentation. The web tool could not retrieve it during implementation; no unseen policy text is asserted. A real [deleted event response](evidence/deleted-source.geojson) independently verifies the explicit status format.
- [USGS copyright guidance](https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits). Data remain attributed to USGS; attribution does not imply endorsement.

## Reference coastline: Natural Earth

The coastline is Natural Earth **1:110m, version 4.1.0**, supplied as public-domain data. The [dataset page](https://www.naturalearthdata.com/downloads/110m-physical-vectors/110m-coastline/) had a malformed download link when checked. Its officially linked [repository](https://github.com/nvkelso/natural-earth-vector) provided the alternative. Repository tree/blob IDs and hashes identify what was acquired; [terms](https://www.naturalearthdata.com/about/terms-of-use/) are recorded alongside it.

The transformation script is [reference.mjs](../scripts/reference.mjs). Local output and [provenance](../frontend/public/reference/provenance.json) are bundled with the frontend. Runtime needs no external tile, font, or coastline service.

## Saved demo

The [manifest](../data/demo/manifest.json) records capture range, actual requests and headers, response hashes, and transformations. [events.geojson](../data/demo/events.geojson) contains only captured real features, sorted and filtered to intervals that include the start and exclude the end. The [capture folder](../data/demo/capture/) retains original per-query bodies.

Initial version observation is capture time. No earlier revision is fabricated. Synthetic contract, conflict, deletion, and benchmark records remain separate test data.

## Technology references

Implementation consulted primary documentation for [Node releases](https://nodejs.org/en/about/previous-releases), [Fiber/React pairing](https://r3f.docs.pmnd.rs/getting-started/introduction), [Three.js](https://threejs.org/docs/), [Vite](https://vite.dev/guide/), [PostGIS images and storage paths](https://hub.docker.com/r/postgis/postgis/), [FastAPI containers](https://fastapi.tiangolo.com/deployment/docker/), and [Compose startup order](https://docs.docker.com/compose/how-tos/startup-order/).

Registry selections, peer constraints, and image digests are retained in [Stage 0](evidence/stage0.json), [selected versions](evidence/selected-versions.json), and the lockfiles. Dependencies retain their own licenses; see [Third-party notices](../THIRD_PARTY_NOTICES.md).
