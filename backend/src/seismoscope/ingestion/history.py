from collections.abc import Iterator
from datetime import datetime, timedelta
from typing import Any

from seismoscope.ingestion.http import CATALOG, Fetch, SourceClient
from seismoscope.normalization.source import epoch, iso


def parameters(
    start: datetime, end: datetime, updated_after: datetime | None = None
) -> dict[str, Any]:
    result: dict[str, Any] = dict(
        format="geojson",
        starttime=iso(start),
        endtime=iso(end),
        minlatitude=-12,
        maxlatitude=7,
        minlongitude=94,
        maxlongitude=142,
        minmagnitude=3.5,
        eventtype="earthquake",
        orderby="time-asc",
        limit=1000,
        nodata=204,
        includedeleted="true",
    )
    if updated_after:
        result["updatedafter"] = iso(updated_after)
    return result


def chunks(start: datetime, end: datetime) -> Iterator[tuple[datetime, datetime]]:
    if not timedelta(0) < end - start <= timedelta(days=366):
        raise ValueError("Range must be >0 and <=366 days")
    while start < end:
        stop = min(start + timedelta(days=1), end)
        yield start, stop
        start = stop


def acquire(
    client: SourceClient, start: datetime, end: datetime, updated_after: datetime | None = None
) -> Iterator[tuple[datetime, datetime, Fetch, str]]:
    result = client.fetch(CATALOG, parameters(start, end, updated_after))
    features = result.data["features"] if result.data else []
    if len(features) >= 1000:
        if (end - start).total_seconds() <= 1:
            yield start, end, result, "overflow"
        else:
            mid = start + (end - start) / 2
            yield from acquire(client, start, mid, updated_after)
            yield from acquire(client, mid, end, updated_after)
    else:
        yield start, end, result, "complete"


def within(features: list[Any], start: datetime, end: datetime) -> list[Any]:
    # Malformed features are preserved for quarantine instead of dropped silently.
    result = []
    for feature in features:
        try:
            instant = epoch(feature["properties"]["time"])
        except (ValueError, KeyError, TypeError, OverflowError):
            result.append(feature)
            continue
        if start <= instant < end:
            result.append(feature)
    return result
