from copy import deepcopy
from datetime import UTC, datetime, timedelta

import pytest

from seismoscope.ingestion.history import chunks, within
from seismoscope.normalization.source import (
    canonical_hash,
    envelope,
    epoch,
    in_scope,
    normalize,
    parse_instant,
    revision,
    safe_url,
)
from seismoscope.schemas.api import EventQuery
from seismoscope.worker.freshness import freshness


def test_epoch_and_offset():
    assert epoch(1700000000000) == datetime(2023, 11, 14, 22, 13, 20, tzinfo=UTC)
    assert parse_instant("2023-11-15T05:13:20+07:00") == epoch(1700000000000)
    with pytest.raises(ValueError):
        parse_instant("2023-11-15")
    assert epoch(1700000000).year == 1970  # Seconds must never be interpreted as a 2023 instant.


@pytest.mark.parametrize("value", [None, 0.0, -0.1])
def test_nullable_and_negative(feature, value):
    feature["properties"]["mag"] = value
    feature["geometry"]["coordinates"][2] = value
    result = normalize(feature)
    assert result["magnitude"] == value
    assert result["depth_km"] == value
    assert result["magnitude_type"] == "mb"


@pytest.mark.parametrize(
    "coords",
    [
        [-7, 110, 10],
        [110, -7, 1001],
        [110, -7, -101],
        [float("nan"), -7, 10],
        [110, -7, float("inf")],
    ],
)
def test_invalid_coordinates(feature, coords):
    feature["geometry"]["coordinates"] = coords
    with pytest.raises(ValueError):
        normalize(feature)


def test_hash_and_ordering(feature):
    a = normalize(feature)
    raw = deepcopy(feature)
    raw["properties"]["url"] = "https://evil.example/"
    b = normalize(raw)
    assert canonical_hash(a) == canonical_hash(b)
    assert b["source_url"] is None
    assert revision(a, b)[0] == "noop"
    b["source_updated_at"] = "2023-11-14T22:13:22.000Z"
    assert revision(a, b) == ("metadata_only", [], True)
    b["magnitude"] = 5
    assert revision(a, b) == ("parameters", ["magnitude"], True)
    b["source_updated_at"] = a["source_updated_at"]
    assert revision(a, b) == ("conflict", ["magnitude"], False)
    b["source_updated_at"] = "2023-11-14T22:13:19.000Z"
    assert revision(a, b)[0] == "out_of_order"


def test_unknown_review_and_non_earthquake(feature):
    feature["properties"]["status"] = "future-new-value"
    assert normalize(feature)["review_status"] == "future-new-value"
    feature["properties"]["type"] = "quarry blast"
    assert not in_scope(normalize(feature))


@pytest.mark.parametrize(
    "url",
    [
        "http://earthquake.usgs.gov/a",
        "https://earthquake.usgs.gov.evil/a",
        "https://user@earthquake.usgs.gov/a",
        "javascript:alert(1)",
    ],
)
def test_url_allowlist(url):
    assert safe_url(url) is None


def test_envelope_and_boundaries(feature):
    with pytest.raises(ValueError):
        envelope({"type": "FeatureCollection", "metadata": {}, "features": []})
    assert (
        envelope(
            {
                "type": "FeatureCollection",
                "metadata": {"generated": 1700000000000, "status": 200, "count": 0},
                "features": [],
            }
        )[1]
        == []
    )
    start = epoch(feature["properties"]["time"])
    assert within([feature], start, start + timedelta(seconds=1)) == [feature]
    assert within([feature], start - timedelta(seconds=1), start) == []
    assert len(list(chunks(start, start + timedelta(days=2)))) == 2
    with pytest.raises(ValueError):
        list(chunks(start, start + timedelta(days=367)))


@pytest.mark.parametrize(
    "delta,status", [(0, "fresh"), (301, "delayed"), (901, "stale"), (-121, "clock_error")]
)
def test_freshness(delta, status):
    now = datetime(2026, 12, 15, tzinfo=UTC)
    state = dict(
        source_generated_at=now - timedelta(seconds=delta),
        last_validated_at=now,
        heartbeat_at=now,
        last_complete_ingest_at=now,
    )
    assert freshness("live", state, now) == status
    assert freshness("demo", state, now) == "snapshot"
    state["heartbeat_at"] = now - timedelta(seconds=181)
    assert freshness("live", state, now) == ("clock_error" if delta < -120 else "stale")
    assert freshness("live", {}, now) == "unknown"


@pytest.mark.parametrize(
    "extra",
    [
        {"bbox": "142,-12,94,7"},
        {"min_magnitude": float("nan")},
        {"max_depth_km": 1001},
        {"min_depth_km": 10, "max_depth_km": 0},
    ],
)
def test_invalid_filter(extra):
    with pytest.raises(ValueError):
        EventQuery(start="2026-12-01T00:00:00Z", end="2026-12-15T00:00:00Z", **extra)
