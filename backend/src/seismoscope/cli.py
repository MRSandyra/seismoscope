import hashlib
import json
from datetime import timedelta
from pathlib import Path
from typing import Annotated, Any

import structlog
import typer
from alembic import command
from alembic.config import Config
from sqlalchemy import text

from seismoscope.config import settings
from seismoscope.db.connection import dataset_lock, engine
from seismoscope.ingestion.history import acquire, chunks, parameters, within
from seismoscope.ingestion.http import CATALOG, FEED, Fetch, SourceClient, SourceError
from seismoscope.ingestion.storage import maintain
from seismoscope.normalization.source import (
    envelope,
    in_scope,
    iso,
    normalize,
    parse_instant,
    utcnow,
)
from seismoscope.repositories.events import ensure_dataset, ingest
from seismoscope.worker.service import backfill as import_history
from seismoscope.worker.service import feed_once, run

structlog.configure(
    processors=[structlog.processors.TimeStamper(fmt="iso"), structlog.processors.JSONRenderer()]
)
app = typer.Typer(no_args_is_help=True, pretty_exceptions_enable=False)


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, indent=2, ensure_ascii=False, default=str, allow_nan=False),
        encoding="utf8",
    )


@app.command()
def verify_sources(
    output: Annotated[Path, typer.Option()] = Path("../docs/evidence/worker-sources"),
) -> None:
    output.mkdir(parents=True, exist_ok=True)
    end = utcnow()
    regional = parameters(end - timedelta(days=7), end)
    regional.update(limit=3, orderby="time")
    report: dict[str, Any] = {
        "checked_at": iso(end),
        "client": "worker httpx (container)"
        if Path("/.dockerenv").exists()
        else "worker httpx (host)",
        "checks": [],
    }
    client = SourceClient()
    for name, url, params in [
        ("all_hour", FEED.replace("all_day", "all_hour"), None),
        ("all_day", FEED, None),
        ("catalog", CATALOG, regional),
    ]:
        try:
            result = client.fetch(url, params)
            path = output / f"{name}.geojson"
            path.write_bytes(result.body)
            generated, features = envelope(result.data) if result.data else (None, [])
            invalid = []
            for index, feature in enumerate(features):
                try:
                    normalize(feature)
                except (ValueError, TypeError, OverflowError) as exc:
                    invalid.append({"index": index, "reason": str(exc)})
            report["checks"].append(
                {
                    "name": name,
                    "status": "failed"
                    if invalid
                    else ("verified" if features else "reachable_empty"),
                    "checked_at": iso(result.fetched_at),
                    "url": result.url,
                    "http_status": result.status,
                    "headers": result.headers,
                    "source_generated_at": iso(generated) if generated else None,
                    "generated_age_seconds": (result.fetched_at - generated).total_seconds()
                    if generated
                    else None,
                    "count": len(features),
                    "sha256": result.sha256,
                    "body": path.name,
                    "invalid_features": invalid,
                    "sample": normalize(features[0]) if features and not invalid else None,
                }
            )
        except SourceError as exc:
            report["checks"].append(
                {
                    "name": name,
                    "status": "blocked",
                    "url": url,
                    "error_code": exc.code,
                    "http_status": exc.status,
                }
            )
    client.close()
    write_json(output / "report.json", report)
    typer.echo(json.dumps(report, default=str))
    if any(x["status"] in ("blocked", "failed") for x in report["checks"]):
        raise typer.Exit(1)


@app.command()
def capture_demo(
    start: Annotated[str, typer.Option()],
    end: Annotated[str, typer.Option()],
    output: Annotated[Path, typer.Option()] = Path("../data/demo"),
) -> None:
    lo, hi = parse_instant(start), parse_instant(end)
    output.mkdir(parents=True, exist_ok=True)
    if (output / "manifest.json").exists():
        raise ValueError("Capture output already exists; choose a new snapshot directory")
    evidence = output / "capture"
    evidence.mkdir(exist_ok=True)
    client = SourceClient()
    events: dict[str, Any] = {}
    requests: list[dict[str, Any]] = []
    generated: list[str] = []
    for a, b in chunks(lo, hi):
        for lower, upper, result, quality in acquire(client, a, b):
            if quality != "complete":
                raise RuntimeError("Capture overflow: narrow range")
            name = result.sha256 + ".geojson"
            (evidence / name).write_bytes(result.body)
            if result.data:
                gen, features = envelope(result.data)
                generated.append(iso(gen))
                for feature in within(features, lower, upper):
                    value = normalize(feature)
                    if value["event_type"] != "earthquake":
                        raise RuntimeError("Unexpected event type in capture")
                    old = events.get(value["event_id"])
                    if (
                        old is None
                        or old["properties"]["updated"] < feature["properties"]["updated"]
                    ):
                        events[value["event_id"]] = feature
            requests.append(
                {
                    "url": result.url,
                    "http_status": result.status,
                    "headers": result.headers,
                    "sha256": result.sha256,
                    "body": f"capture/{name}",
                    "fetched_at": iso(result.fetched_at),
                }
            )
    client.close()
    fetched = utcnow()
    features = sorted(events.values(), key=lambda f: (f["properties"]["time"], f["id"]))
    body = {
        "type": "FeatureCollection",
        "metadata": {
            "generated": int(fetched.timestamp() * 1000),
            "status": 200,
            "count": len(features),
            "title": "USGS real frozen capture",
        },
        "features": features,
    }
    write_json(output / "events.geojson", body)
    raw = (output / "events.geojson").read_bytes()
    if len(raw) > 8 * 1024 * 1024 or len(features) > 5000:
        raise RuntimeError("Capture exceeds demo bounds: narrow range explicitly")
    reference_path = (
        Path(__file__).resolve().parents[3] / "data/reference/coastline-provenance.json"
    )
    reference = json.loads(reference_path.read_text(encoding="utf8"))
    manifest: dict[str, Any] = {
        "schema_version": 1,
        "dataset_id": "demo-v1",
        "title": "Indonesia dan sekitarnya",
        "provider": "USGS",
        "capture_start": iso(lo),
        "capture_end": iso(hi),
        "snapshot_at": iso(fetched),
        "fetched_at": iso(fetched),
        "source_generated_at": generated,
        "bbox": [94, -12, 142, 7],
        "acquisition_min_magnitude": 3.5,
        "event_count": len(features),
        "requests": requests,
        "file_hashes": {"events.geojson": hashlib.sha256(raw).hexdigest()},
        "reference_coastline": {"name": "Natural Earth 1:110m coastline", **reference},
        "transformation_steps": [
            "daily scoped query",
            "half-open interval filtering",
            "deduplicate event ID by latest observed source timestamp",
            "sort time/ID",
        ],
        "data_limitations": [
            "initial observed versions only",
            "not complete physical detection",
            "not a political Indonesia boundary",
            "no publication history reconstruction",
        ],
        "source_documentation_urls": [
            "https://earthquake.usgs.gov/fdsnws/event/1/",
            "https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php",
        ],
    }
    write_json(
        output / "source-status.json",
        {
            "status": "snapshot",
            "snapshot_at": iso(fetched),
            "fetched_at": iso(fetched),
            "source_generated_at": generated,
            "capture_start": iso(lo),
            "capture_end": iso(hi),
        },
    )
    manifest["file_hashes"]["source-status.json"] = hashlib.sha256(
        (output / "source-status.json").read_bytes()
    ).hexdigest()
    write_json(output / "manifest.json", manifest)
    typer.echo(
        f"Captured {len(features)} real USGS events; SHA256 {manifest['file_hashes']['events.geojson']}"
    )


def seed(manifest_path: Path, replace: bool = False) -> None:
    db = engine()
    manifest = json.loads(manifest_path.read_text(encoding="utf8"))
    if (
        manifest["dataset_id"] != "demo-v1"
        or manifest["bbox"] != [94, -12, 142, 7]
        or manifest["acquisition_min_magnitude"] != 3.5
    ):
        raise ValueError("Incompatible demo scope")
    sha = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    body = (manifest_path.parent / "events.geojson").read_bytes()
    for filename, expected in manifest["file_hashes"].items():
        if filename not in ("events.geojson", "source-status.json"):
            raise ValueError("Unexpected manifest file path")
        if hashlib.sha256((manifest_path.parent / filename).read_bytes()).hexdigest() != expected:
            raise ValueError("Demo file hash mismatch")
    if hashlib.sha256(body).hexdigest() != manifest["file_hashes"]["events.geojson"]:
        raise ValueError("Demo hash mismatch")
    data = json.loads(body)
    _, features = envelope(data)
    if len(features) != manifest["event_count"]:
        raise ValueError("Demo count mismatch")
    lo, hi = parse_instant(manifest["capture_start"]), parse_instant(manifest["capture_end"])
    if not lo < hi or len(features) > 5000 or len(body) > 8 * 1024 * 1024:
        raise ValueError("Demo bounds invalid")
    for raw in features:
        normalized = normalize(raw)
        if not in_scope(normalized) or not lo <= parse_instant(normalized["origin_at"]) < hi:
            raise ValueError("Demo feature outside manifest scope")
    with dataset_lock(db, "demo-v1"):
        ensure_dataset(db, "demo-v1", "demo")
        with db.connect() as conn:
            old = conn.scalar(
                text("SELECT manifest_sha256 FROM datasets WHERE dataset_id='demo-v1'")
            )
        if old == sha:
            with db.begin() as conn:
                conn.execute(
                    text("""UPDATE worker_state SET last_fetch_success_at=:f,
                    source_generated_at=:g,quality='complete' WHERE dataset_id='demo-v1'"""),
                    {
                        "f": manifest["fetched_at"],
                        "g": max(manifest["source_generated_at"], default=None),
                    },
                )
            typer.echo("Demo already seeded; no changes")
            return
        if old and not replace:
            raise ValueError("Manifest changed; seed-demo --replace-demo explicitly required")
        fetched = parse_instant(manifest["fetched_at"])
        with db.begin() as conn:
            if old:
                conn.execute(
                    text("UPDATE events SET current_version_id=NULL WHERE dataset_id='demo-v1'")
                )
                for table in (
                    "coverage_intervals",
                    "quarantined_features",
                    "event_versions",
                    "events",
                    "ingest_runs",
                ):
                    conn.execute(text(f"DELETE FROM {table} WHERE dataset_id='demo-v1'"))
            ingest(
                conn,
                "demo-v1",
                Fetch("local verified capture", 200, body, data, {}, fetched, 0),
                "seed",
                (lo, hi),
                observed=fetched,
            )
            conn.execute(
                text("""UPDATE datasets SET snapshot_at=:s,manifest_sha256=:h,manifest=CAST(:m AS jsonb)
                WHERE dataset_id='demo-v1'"""),
                {"s": fetched, "h": sha, "m": json.dumps(manifest)},
            )
            conn.execute(
                text("""UPDATE worker_state SET last_fetch_success_at=:f,
                source_generated_at=:g,quality='complete' WHERE dataset_id='demo-v1'"""),
                {"f": fetched, "g": max(manifest["source_generated_at"], default=None)},
            )


@app.command()
def prepare_db() -> None:
    config = Config(str(Path(__file__).parents[2] / "alembic.ini"))
    command.upgrade(config, "head")
    ensure_dataset(engine(), settings.dataset_id, settings.app_mode)
    if settings.app_mode == "demo":
        seed(settings.demo_manifest)


@app.command()
def seed_demo(
    manifest: Annotated[Path, typer.Option()] = settings.demo_manifest, replace_demo: bool = False
) -> None:
    seed(manifest, replace_demo)


@app.command()
def ingest_once() -> None:
    if settings.app_mode != "live":
        raise ValueError("APP_MODE must be live")
    db, client = engine(), SourceClient()
    with dataset_lock(db, settings.dataset_id):
        typer.echo(feed_once(db, client))
    client.close()


@app.command()
def worker() -> None:
    run(engine())


@app.command(name="backfill")
def backfill_command(
    start: Annotated[str, typer.Option()], end: Annotated[str, typer.Option()]
) -> None:
    if settings.app_mode != "live":
        raise ValueError("APP_MODE must be live")
    db, client = engine(), SourceClient()
    with dataset_lock(db, settings.dataset_id):
        if not import_history(db, client, parse_instant(start), parse_instant(end)):
            raise typer.Exit(1)
    client.close()


@app.command()
def maintain_raw() -> None:
    db = engine()
    with dataset_lock(db, settings.dataset_id):
        typer.echo(
            maintain(
                settings.storage_root,
                settings.raw_retention_hours,
                settings.raw_storage_max_mib,
                db,
            )
        )


@app.command()
def export_openapi(output: Annotated[Path, typer.Option()] = Path("../docs/openapi.json")) -> None:
    from seismoscope.api.main import app as api

    write_json(output, api.openapi())
