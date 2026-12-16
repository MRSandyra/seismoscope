import json
import math
import time
import uuid
from contextlib import nullcontext
from datetime import datetime
from typing import Any

from sqlalchemy import Connection, Engine, text

from seismoscope.ingestion.history import within
from seismoscope.ingestion.http import Fetch
from seismoscope.normalization.source import (
    canonical_hash,
    digest,
    envelope,
    in_scope,
    iso,
    normalize,
    revision,
    utcnow,
)


def json_value(value: Any) -> str:
    # Invalid source numbers must still be auditable without emitting invalid JSONB.
    def clean(v: Any) -> Any:
        if isinstance(v, float) and not math.isfinite(v):
            return str(v)
        if isinstance(v, list):
            return [clean(x) for x in v]
        if isinstance(v, dict):
            return {k: clean(x) for k, x in v.items()}
        return v

    return json.dumps(clean(value), ensure_ascii=False, default=str, allow_nan=False)


def ensure_dataset(db: Engine, dataset: str, mode: str) -> None:
    with db.begin() as conn:
        conn.execute(
            text("""INSERT INTO datasets(dataset_id,kind,title,source_description)
            VALUES(:d,:m,:t,'USGS scoped catalog') ON CONFLICT DO NOTHING"""),
            {"d": dataset, "m": mode, "t": "Indonesia dan sekitarnya"},
        )
        conn.execute(
            text("INSERT INTO worker_state(dataset_id) VALUES(:d) ON CONFLICT DO NOTHING"),
            {"d": dataset},
        )


def upsert(
    conn: Connection, dataset: str, payload: dict[str, Any], raw: Any, run: str, observed: datetime
) -> str:
    event = payload["event_id"]
    old = (
        conn.execute(
            text("SELECT * FROM events WHERE dataset_id=:d AND event_id=:e FOR UPDATE"),
            {"d": dataset, "e": event},
        )
        .mappings()
        .first()
    )
    if not old and not in_scope(payload):
        return "ignored"
    if old and payload["event_type"] != "earthquake":
        # Preserve observed type changes for audit, API query excludes them.
        pass
    canonical = canonical_hash(payload)
    duplicate = conn.scalar(
        text("""SELECT version_id FROM event_versions WHERE dataset_id=:d
        AND event_id=:e AND source_updated_at=:u AND canonical_hash=:h"""),
        {"d": dataset, "e": event, "u": payload["source_updated_at"], "h": canonical},
    )
    if duplicate:
        conn.execute(
            text("UPDATE events SET last_observed_at=:o WHERE dataset_id=:d AND event_id=:e"),
            {"d": dataset, "e": event, "o": observed},
        )
        return "duplicate"
    kind, fields, current = revision(old["payload"], payload) if old else ("initial", [], True)
    if current and old and payload["is_deleted"] and not old["is_deleted"]:
        kind = "deletion"
    params = {
        "d": dataset,
        "e": event,
        "u": payload["source_updated_at"],
        "o": observed,
        "h": canonical,
        "rawhash": digest(raw),
        "p": json_value(payload),
        "raw": json_value(raw),
        "kind": kind,
        "fields": json_value(fields),
        "current": current,
        "run": run,
        "lon": payload["longitude"],
        "lat": payload["latitude"],
        "origin": payload["origin_at"],
        "mag": payload["magnitude"],
        "depth": payload["depth_km"],
        "deleted": payload["is_deleted"],
    }
    if not old:
        conn.execute(
            text("""INSERT INTO events(dataset_id,event_id,origin_at,source_updated_at,
            location,magnitude,depth_km,payload,current_payload_hash,first_observed_at,last_observed_at)
            VALUES(:d,:e,:origin,:u,ST_SetSRID(ST_MakePoint(:lon,:lat),4326),:mag,:depth,
            CAST(:p AS jsonb),:h,:o,:o)"""),
            params,
        )
    version_id = conn.scalar(
        text("""INSERT INTO event_versions(dataset_id,event_id,source_updated_at,
        observed_at,ingest_run_id,canonical_hash,raw_feature_hash,normalized_payload,raw_feature,
        change_kind,changed_fields,became_current) VALUES(:d,:e,:u,:o,:run,:h,:rawhash,
        CAST(:p AS jsonb),CAST(:raw AS jsonb),:kind,CAST(:fields AS jsonb),:current) RETURNING version_id"""),
        params,
    )
    params["v"] = version_id
    if current:
        conn.execute(
            text("""UPDATE events SET origin_at=:origin,source_updated_at=:u,
            location=ST_SetSRID(ST_MakePoint(:lon,:lat),4326), magnitude=:mag,depth_km=:depth,
            payload=CAST(:p AS jsonb),current_payload_hash=:h,current_version_id=:v,
            last_observed_at=:o,is_deleted=:deleted,unresolved_conflict=false,
            deleted_observed_at=CASE WHEN :deleted THEN :o ELSE NULL END
            WHERE dataset_id=:d AND event_id=:e"""),
            params,
        )
    elif kind == "conflict":
        conn.execute(
            text(
                "UPDATE events SET unresolved_conflict=true,last_observed_at=:o "
                "WHERE dataset_id=:d AND event_id=:e"
            ),
            params,
        )
    return kind


def ingest(
    db: Engine | Connection,
    dataset: str,
    fetch: Fetch,
    kind: str,
    interval: tuple[datetime, datetime] | None = None,
    quality: str = "complete",
    observed: datetime | None = None,
    raw_reference: str | None = None,
) -> dict[str, Any]:
    tick = time.perf_counter()
    observed = observed or utcnow()
    generated, features = envelope(fetch.data) if fetch.data else (None, [])
    if interval:
        features = within(features, *interval)
    run = str(uuid.uuid4())
    counts: dict[str, int] = {"received": len(features), "valid": 0, "quarantined": 0}
    transaction = db.begin() if isinstance(db, Engine) else nullcontext(db)
    with transaction as conn:
        conn.execute(
            text("""INSERT INTO ingest_runs(run_id,dataset_id,job_kind,started_at,status,
            url,http_status,source_generated_at,fetched_at,body_sha256,raw_reference)
            VALUES(:r,:d,:k,:o,'running',:url,:s,:g,:f,:hash,:raw)"""),
            {
                "r": run,
                "d": dataset,
                "k": kind,
                "o": observed,
                "url": fetch.url,
                "s": fetch.status,
                "g": generated,
                "f": fetch.fetched_at,
                "hash": fetch.sha256,
                "raw": raw_reference,
            },
        )
        for index, raw in enumerate(features):
            try:
                payload = normalize(raw)
            except (ValueError, TypeError, OverflowError) as exc:
                counts["quarantined"] += 1
                conn.execute(
                    text("""INSERT INTO quarantined_features(dataset_id,run_id,feature_index,
                    reason_code,raw_feature,observed_at) VALUES(:d,:r,:i,:reason,CAST(:raw AS jsonb),:o)"""),
                    {
                        "d": dataset,
                        "r": run,
                        "i": index,
                        "reason": str(exc)[:120],
                        "raw": json_value(raw),
                        "o": observed,
                    },
                )
                continue
            counts["valid"] += 1
            outcome = upsert(conn, dataset, payload, raw, run, observed)
            counts[outcome] = counts.get(outcome, 0) + 1
        partial = counts["quarantined"] > 0 or quality != "complete"
        status = "partial" if partial else "success"
        conn.execute(
            text("""UPDATE ingest_runs SET ended_at=:o,status=:s,counts=CAST(:c AS jsonb),
            elapsed_ms=:elapsed WHERE run_id=:r"""),
            {
                "o": utcnow(),
                "s": status,
                "c": json_value(counts),
                "elapsed": (time.perf_counter() - tick) * 1000,
                "r": run,
            },
        )
        if interval:
            conn.execute(
                text("""INSERT INTO coverage_intervals(dataset_id,job_id,start_at,end_at,
                completed_at,quality) VALUES(:d,:r,:s,:e,:o,:q)"""),
                {
                    "d": dataset,
                    "r": run,
                    "s": interval[0],
                    "e": interval[1],
                    "o": observed,
                    "q": "partial" if partial else "complete",
                },
            )
        if kind == "feed":
            conflict = conn.scalar(
                text(
                    "SELECT EXISTS(SELECT 1 FROM events WHERE dataset_id=:d AND unresolved_conflict)"
                ),
                {"d": dataset},
            )
            conn.execute(
                text("""UPDATE worker_state SET last_checked_at=:o,last_fetch_success_at=:o,
                last_validated_at=CASE WHEN :ok THEN :o ELSE last_validated_at END,
                last_complete_ingest_at=CASE WHEN :ok THEN :o ELSE last_complete_ingest_at END,
                source_generated_at=:g,quality=:q,error_code=NULL WHERE dataset_id=:d"""),
                {
                    "o": observed,
                    "g": generated,
                    "q": "degraded" if partial or conflict else "complete",
                    "ok": not partial,
                    "d": dataset,
                },
            )
        elif partial or counts.get("conflict", 0):
            conn.execute(
                text("UPDATE worker_state SET quality='degraded' WHERE dataset_id=:d"),
                {"d": dataset},
            )
    return {
        "run_id": run,
        "elapsed_ms": (time.perf_counter() - tick) * 1000,
        "status": status,
        "counts": counts,
        "source_generated_at": iso(generated) if generated else None,
    }


def coverage(conn: Connection, dataset: str, start: datetime, end: datetime) -> dict[str, Any]:
    rows = conn.execute(
        text("""SELECT start_at,end_at FROM coverage_intervals
        WHERE dataset_id=:d AND quality='complete' AND start_at<:end AND end_at>:start
        ORDER BY start_at"""),
        {"d": dataset, "start": start, "end": end},
    ).all()
    merged: list[list[datetime]] = []
    for a, b in rows:
        a, b = max(a, start), min(b, end)
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(b, merged[-1][1])
        else:
            merged.append([a, b])
    gaps, cursor = [], start
    for a, b in merged:
        if cursor < a:
            gaps.append([iso(cursor), iso(a)])
        cursor = max(cursor, b)
    if cursor < end:
        gaps.append([iso(cursor), iso(end)])
    return {
        "status": "complete" if not gaps else ("partial" if merged else "unknown"),
        "complete_intervals": [[iso(a), iso(b)] for a, b in merged],
        "gaps": gaps,
        "acquisition_min_magnitude": 3.5,
    }
