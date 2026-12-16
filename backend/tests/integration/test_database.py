import json
import os
from copy import deepcopy
from datetime import timedelta
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError

from seismoscope.api.main import app
from seismoscope.config import settings
from seismoscope.db.connection import dataset_lock, engine
from seismoscope.ingestion.http import Fetch
from seismoscope.normalization.source import epoch, utcnow
from seismoscope.repositories.events import ensure_dataset, ingest

pytestmark = pytest.mark.skipif(
    os.environ.get("TEST_ISOLATED") != "1", reason="Requires isolated PostGIS compose test stack"
)


@pytest.fixture(scope="module")
def database():
    assert "127.0.0.1:55432/" in settings.database_url, "Refusing non-test database"
    db = engine()
    cfg = Config(str(Path(__file__).parents[2] / "alembic.ini"))
    command.upgrade(cfg, "head")
    command.upgrade(cfg, "head")
    with db.connect() as c:
        assert c.scalar(text("SELECT PostGIS_Version()"))
    yield db
    db.dispose()


@pytest.fixture(autouse=True)
def clean(database):
    with database.begin() as c:
        c.execute(text("UPDATE events SET current_version_id=NULL"))
        for t in (
            "coverage_intervals",
            "quarantined_features",
            "event_versions",
            "events",
            "ingest_runs",
            "worker_state",
            "datasets",
        ):
            c.execute(text(f"DELETE FROM {t}"))
    ensure_dataset(database, "live", "live")
    ensure_dataset(database, "demo-v1", "demo")


def fetch(features):
    data = {
        "type": "FeatureCollection",
        "metadata": {"status": 200, "generated": 1700000000000, "count": len(features)},
        "features": features,
    }
    return Fetch("synthetic test only", 200, json.dumps(data).encode(), data, {}, utcnow(), 1)


def counts(database):
    with database.connect() as c:
        return c.scalar(text("SELECT count(*) FROM events")), c.scalar(
            text("SELECT count(*) FROM event_versions")
        )


def test_idempotence_order_conflict(database, feature):
    ingest(database, "live", fetch([feature]), "test")
    ingest(database, "live", fetch([feature]), "test")
    assert counts(database) == (1, 1)
    modified = deepcopy(feature)
    modified["properties"]["mag"] = 5
    result = ingest(database, "live", fetch([modified]), "test")
    assert result["counts"]["conflict"] == 1
    modified["properties"]["updated"] -= 1
    assert ingest(database, "live", fetch([modified]), "test")["counts"]["out_of_order"] == 1
    modified["properties"]["updated"] += 2
    assert ingest(database, "live", fetch([modified]), "test")["counts"]["parameters"] == 1
    modified["properties"]["updated"] += 1
    assert ingest(database, "live", fetch([modified]), "test")["counts"]["metadata_only"] == 1
    with database.connect() as c:
        row = c.execute(text("SELECT magnitude,unresolved_conflict FROM events")).one()
        assert row == (5, False)


def test_invalid_envelope_partial_and_rollback(database, feature):
    invalid = fetch([feature])
    invalid.data["type"] = "Feature"
    with pytest.raises(ValueError):
        ingest(database, "live", invalid, "test")
    assert counts(database) == (0, 0)
    broken = deepcopy(feature)
    broken["geometry"]["coordinates"][2] = 2000
    result = ingest(database, "live", fetch([feature, broken]), "test")
    assert result["status"] == "partial"
    assert counts(database) == (1, 1)
    with pytest.raises(DBAPIError), database.begin() as conn:
        conn.execute(text("UPDATE events SET magnitude=9"))
        conn.execute(text("SELECT 1/0"))
    with database.connect() as conn:
        assert conn.scalar(text("SELECT magnitude FROM events")) == 4


def test_lock_rejects_second_mutator(database):
    with dataset_lock(database, "live"), pytest.raises(RuntimeError, match="Dataset busy"):
        with dataset_lock(database, "live"):
            pass


def test_dataset_and_foreign_version_isolation(database, feature, monkeypatch):
    ingest(database, "live", fetch([feature]), "test")
    feature["id"] = "other"
    ingest(database, "demo-v1", fetch([feature]), "test")
    with database.connect() as c:
        other = c.scalar(text("SELECT current_version_id FROM events WHERE dataset_id='demo-v1'"))
    from seismoscope.api import main

    monkeypatch.setattr(main, "db", lambda: database)
    client = TestClient(app)
    assert client.get(f"/api/v1/events/synthetic-a?version_id={other}").status_code == 404
    assert client.get("/api/v1/events/other").status_code == 404
    with pytest.raises(DBAPIError), database.begin() as c:
        c.execute(
            text("UPDATE events SET current_version_id=:v WHERE dataset_id='live'"), {"v": other}
        )


def test_api_spatial_time_null_and_readonly(database, feature, monkeypatch):
    ingest(database, "live", fetch([feature]), "test")
    unknown = deepcopy(feature)
    unknown["id"] = "unknown"
    unknown["properties"]["mag"] = None
    unknown["geometry"]["coordinates"][2] = None
    ingest(database, "live", fetch([unknown]), "test")
    from seismoscope.api import main

    monkeypatch.setattr(main, "db", lambda: database)
    client = TestClient(app)
    query = {"start": "2023-11-14T22:13:20Z", "end": "2023-11-15T00:00:00Z"}
    one = client.get("/api/v1/events", params=query)
    assert one.status_code == 200, one.text
    assert one.json()["count"] == 1
    assert (
        client.get("/api/v1/events", params={**query, "include_unknown_magnitude": True}).json()[
            "count"
        ]
        == 2
    )
    assert (
        client.get(
            "/api/v1/events",
            params={**query, "include_unknown_magnitude": True, "include_unknown_depth": False},
        ).json()["count"]
        == 1
    )
    assert (
        client.get("/api/v1/events", params={**query, "bbox": "120,-12,142,7"}).json()["count"] == 0
    )
    assert client.get("/api/v1/events", params={**query, "end": query["start"]}).status_code == 422
    assert client.get("/api/v1/events", params={**query, "start": "2023-11-14"}).status_code == 422
    assert (
        client.get("/api/v1/events", params=query).json()["snapshot_id"]
        == one.json()["snapshot_id"]
    )
    readonly = create_engine(os.environ["TEST_API_URL"])
    with readonly.connect() as c:
        assert c.scalar(text("SELECT count(*) FROM events")) == 2
    with pytest.raises(DBAPIError), readonly.begin() as c:
        c.execute(text("DELETE FROM events"))
    worker = create_engine(os.environ["TEST_WORKER_URL"])
    with worker.connect() as c:
        assert not c.scalar(text("SELECT rolsuper FROM pg_roles WHERE rolname=current_user"))


def test_absence_is_not_deletion_and_half_open(database, feature):
    time = epoch(feature["properties"]["time"])
    ingest(database, "live", fetch([feature]), "test", (time, time + timedelta(seconds=1)))
    ingest(database, "live", fetch([]), "test")
    assert counts(database) == (1, 1)
    with database.connect() as c:
        assert c.scalar(text("SELECT is_deleted FROM events")) is False
    feature["id"] = "on-end"
    ingest(database, "live", fetch([feature]), "test", (time - timedelta(seconds=1), time))
    assert counts(database) == (1, 1)


def test_seed_idempotent(database, monkeypatch):
    from seismoscope.cli import seed

    monkeypatch.setattr("seismoscope.cli.engine", lambda: database)
    manifest = Path(__file__).parents[3] / "data/demo/manifest.json"
    seed(manifest)
    before = counts(database)
    seed(manifest)
    assert counts(database) == before
    assert before == (20, 20)


def test_explicit_deletion_and_frozen_detail(database, feature, monkeypatch):
    ingest(database, "live", fetch([feature]), "test")
    from seismoscope.api import main

    monkeypatch.setattr(main, "db", lambda: database)
    client = TestClient(app)
    query = {"start": "2023-11-14T22:13:20Z", "end": "2023-11-15T00:00:00Z"}
    old = client.get("/api/v1/events", params=query).json()
    version = old["events"][0]["version_id"]
    feature["properties"]["updated"] += 1000
    feature["properties"]["mag"] = 5.5
    ingest(database, "live", fetch([feature]), "test")
    new = client.get("/api/v1/events", params=query).json()
    assert new["snapshot_id"] != old["snapshot_id"]
    assert new["events"][0]["magnitude"] == 5.5
    assert client.get(f"/api/v1/events/synthetic-a?version_id={version}").json()["magnitude"] == 4.0
    feature["properties"]["updated"] += 1000
    feature["properties"]["status"] = "deleted"
    assert ingest(database, "live", fetch([feature]), "test")["counts"]["deletion"] == 1
    assert client.get("/api/v1/events", params=query).json()["count"] == 0
    assert client.get("/api/v1/events/synthetic-a").json()["is_deleted"] is True


def test_limit_is_explicit_without_silent_sampling(database, feature, monkeypatch):
    ingest(database, "live", fetch([feature]), "synthetic_limit_setup")
    with database.begin() as c:
        c.execute(
            text("""INSERT INTO events(dataset_id,event_id,origin_at,source_updated_at,location,
            magnitude,depth_km,payload,current_payload_hash,first_observed_at,last_observed_at)
            SELECT e.dataset_id,'synthetic-limit-'||i,e.origin_at,e.source_updated_at,e.location,
            e.magnitude,e.depth_km,e.payload||jsonb_build_object('event_id','synthetic-limit-'||i),
            e.current_payload_hash||i,e.first_observed_at,e.last_observed_at
            FROM events e CROSS JOIN generate_series(1,5000) i
            WHERE e.dataset_id='live' AND e.event_id='synthetic-a'""")
        )
        c.execute(
            text("""INSERT INTO event_versions(dataset_id,event_id,source_updated_at,observed_at,
            ingest_run_id,canonical_hash,raw_feature_hash,normalized_payload,raw_feature,change_kind,
            changed_fields,became_current) SELECT dataset_id,event_id,source_updated_at,now(),
            (SELECT run_id FROM ingest_runs WHERE dataset_id='live' LIMIT 1),current_payload_hash,
            current_payload_hash,payload,'{"fixture":"synthetic limit"}'::jsonb,'initial','[]'::jsonb,true
            FROM events WHERE dataset_id='live' AND current_version_id IS NULL""")
        )
        c.execute(text("ANALYZE events"))
        c.execute(text("ANALYZE event_versions"))
        c.execute(
            text("""UPDATE events e SET current_version_id=v.version_id FROM event_versions v
            WHERE e.dataset_id='live' AND e.dataset_id=v.dataset_id AND e.event_id=v.event_id
            AND e.current_version_id IS NULL""")
        )
    from seismoscope.api import main

    monkeypatch.setattr(main, "db", lambda: database)
    response = TestClient(app).get(
        "/api/v1/events", params={"start": "2023-11-14T22:13:20Z", "end": "2023-11-15T00:00:00Z"}
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "too_many_events"
    assert response.json()["error"]["details"]["count"] == 5001
