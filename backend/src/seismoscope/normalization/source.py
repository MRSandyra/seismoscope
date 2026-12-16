import hashlib
import json
import math
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlparse


def utcnow() -> datetime:
    return datetime.now(UTC)


def iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def parse_instant(value: str) -> datetime:
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.tzinfo is None:
        raise ValueError("Waktu harus ISO8601 dengan Z atau offset")
    return result.astimezone(UTC)


def epoch(value: Any) -> datetime:
    if isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value):
        raise ValueError("invalid_epoch_ms")
    result = datetime.fromtimestamp(value / 1000, UTC)
    if result.year < 1900 or result.year > 2200:
        raise ValueError("invalid_epoch_ms")
    return result


def number(value: Any, nullable: bool = False) -> float | None:
    if value is None and nullable:
        return None
    if isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value):
        raise ValueError("invalid_number")
    return float(value) if value else 0.0


def nullable_text(value: Any) -> str | None:
    if value is not None and not isinstance(value, str):
        raise ValueError("invalid_text")
    return value


def safe_url(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    parsed = urlparse(value)
    return (
        value
        if (
            parsed.scheme == "https"
            and parsed.hostname == "earthquake.usgs.gov"
            and parsed.port in (None, 443)
            and not parsed.username
        )
        else None
    )


def digest(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(
            value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
        ).encode()
    ).hexdigest()


CANONICAL = (
    "origin_at",
    "longitude",
    "latitude",
    "depth_km",
    "magnitude",
    "magnitude_type",
    "place",
    "review_status",
    "event_type",
    "is_deleted",
)


def canonical_hash(value: dict[str, Any]) -> str:
    return digest({key: value[key] for key in CANONICAL})


def normalize(feature: Any) -> dict[str, Any]:
    if not isinstance(feature, dict) or feature.get("type") != "Feature":
        raise ValueError("invalid_feature")
    event_id = feature.get("id")
    if not isinstance(event_id, str) or not event_id or len(event_id) > 128:
        raise ValueError("invalid_id")
    props, geom = feature.get("properties"), feature.get("geometry")
    if not isinstance(props, dict) or not isinstance(geom, dict) or geom.get("type") != "Point":
        raise ValueError("invalid_geometry_or_properties")
    coords = geom.get("coordinates")
    if not isinstance(coords, list) or len(coords) != 3:
        raise ValueError("invalid_coordinates")
    lon, lat, depth = number(coords[0]), number(coords[1]), number(coords[2], True)
    assert lon is not None and lat is not None
    if not -180 <= lon <= 180 or not -90 <= lat <= 90:
        raise ValueError("coordinate_range")
    if depth is not None and not -100 <= depth <= 1000:
        raise ValueError("depth_range")
    return {
        "event_id": event_id,
        "longitude": lon,
        "latitude": lat,
        "depth_km": depth,
        "magnitude": number(props.get("mag"), True),
        "magnitude_type": nullable_text(props.get("magType")),
        "origin_at": iso(epoch(props.get("time"))),
        "source_updated_at": iso(epoch(props.get("updated"))),
        "place": nullable_text(props.get("place")),
        "review_status": nullable_text(props.get("status")),
        "event_type": nullable_text(props.get("type")),
        "is_deleted": props.get("status") == "deleted",
        "source_url": safe_url(props.get("url")),
        "source_identifiers": {k: props.get(k) for k in ("net", "code", "ids")},
    }


def envelope(value: Any) -> tuple[datetime, list[Any]]:
    if not isinstance(value, dict) or value.get("type") != "FeatureCollection":
        raise ValueError("invalid_envelope")
    meta, features = value.get("metadata"), value.get("features")
    if not isinstance(meta, dict) or not isinstance(features, list):
        raise ValueError("invalid_envelope")
    # Catalog 2.9.0 omits count when limit is supplied (verified live evidence).
    if meta.get("status") != 200 or ("count" in meta and meta["count"] != len(features)):
        raise ValueError("invalid_metadata")
    return epoch(meta.get("generated")), features


def in_scope(value: dict[str, Any]) -> bool:
    return (
        value["event_type"] == "earthquake"
        and 94 <= value["longitude"] <= 142
        and -12 <= value["latitude"] <= 7
        and (value["magnitude"] is None or value["magnitude"] >= 3.5)
    )


def revision(old: dict[str, Any], new: dict[str, Any]) -> tuple[str, list[str], bool]:
    fields = [k for k in CANONICAL if old[k] != new[k]]
    if new["source_updated_at"] < old["source_updated_at"]:
        return "out_of_order", fields, False
    if new["source_updated_at"] == old["source_updated_at"]:
        return ("conflict", fields, False) if fields else ("noop", [], False)
    kind = (
        "metadata_only"
        if not fields
        else ("review_status" if fields == ["review_status"] else "parameters")
    )
    return kind, fields, True
