import uuid
from collections import OrderedDict
from datetime import UTC
from functools import lru_cache
from threading import Lock
from typing import Annotated, Any

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError

from seismoscope.config import settings
from seismoscope.db.connection import engine
from seismoscope.normalization.source import digest, iso, utcnow
from seismoscope.repositories.events import coverage
from seismoscope.schemas.api import (
    ConfigDTO,
    CoverageDTO,
    EventDTO,
    EventQuery,
    EventsDTO,
    NormalizedQuery,
    SourceStatusDTO,
    VersionsDTO,
)
from seismoscope.worker.freshness import freshness

app = FastAPI(title="SeismoScope", version="0.1.0")
event_cache: OrderedDict[str, bytes] = OrderedDict()
cache_lock = Lock()


def cached_response(body: bytes) -> Response:
    # Only response creation time is dynamic; event/version payload and query are immutable.
    return Response(
        body.replace(
            b'"generated_at":"__RESPONSE_TIME__"',
            b'"generated_at":"' + iso(utcnow()).encode() + b'"',
            1,
        ),
        media_type="application/json",
    )


@lru_cache
def db() -> Engine:
    return engine()


@app.middleware("http")
async def request_id(request: Request, call_next: Any) -> Any:
    request.state.request_id = str(uuid.uuid4())
    response = await call_next(request)
    response.headers["X-Request-ID"] = request.state.request_id
    return response


def error(
    request: Request, status: int, code: str, message: str, details: Any = None
) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={
            "error": {
                "code": code,
                "message": message,
                "request_id": getattr(request.state, "request_id", "unknown"),
                "details": details or {},
            }
        },
    )


@app.exception_handler(RequestValidationError)
async def invalid(request: Request, exc: RequestValidationError) -> JSONResponse:
    return error(
        request,
        422,
        "invalid_filter",
        "Filter tidak valid. Gunakan waktu ISO8601 dengan Z/offset.",
        [{"field": list(x["loc"]), "message": x["msg"]} for x in exc.errors()],
    )


@app.exception_handler(SQLAlchemyError)
async def unavailable(request: Request, _exc: SQLAlchemyError) -> JSONResponse:
    return error(
        request, 503, "database_unavailable", "Database belum siap. Periksa layanan lokal."
    )


@app.exception_handler(HTTPException)
async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
    if isinstance(exc.detail, dict):
        return error(
            request,
            exc.status_code,
            exc.detail["code"],
            exc.detail["message"],
            exc.detail.get("details"),
        )
    return error(request, exc.status_code, "not_found", "Kejadian atau dataset tidak ditemukan.")


@app.exception_handler(Exception)
async def internal(request: Request, _exc: Exception) -> JSONResponse:
    return error(request, 500, "internal_error", "Terjadi kesalahan internal.")


def dataset(conn: Any) -> Any:
    result = (
        conn.execute(text("SELECT * FROM datasets WHERE dataset_id=:d"), {"d": settings.dataset_id})
        .mappings()
        .first()
    )
    if not result:
        raise HTTPException(
            503, {"code": "dataset_unavailable", "message": "Dataset belum diimpor."}
        )
    return result


@app.get("/health/live")
def live() -> dict[str, str]:
    return {"status": "alive"}


@app.get("/health/ready")
def ready() -> dict[str, str]:
    with db().connect() as conn:
        if conn.scalar(text("SELECT version_num FROM alembic_version")) != "0001":
            raise HTTPException(
                503, {"code": "migration_required", "message": "Migrasi belum siap."}
            )
        dataset(conn)
    return {"status": "ready"}


@app.get("/api/v1/config", response_model=ConfigDTO)
def config() -> Any:
    with db().connect() as conn:
        ds = dataset(conn)
        manifest = ds["manifest"] or {}
        return ConfigDTO(
            mode=settings.app_mode,
            dataset_id=settings.dataset_id,
            snapshot_at=ds["snapshot_at"],
            capture_start=manifest.get("capture_start"),
            capture_end=manifest.get("capture_end"),
        )


COUNTS = """SELECT count(*) FILTER(WHERE change_kind='parameters' AND became_current) AS parameter_revision_count,
 count(*) FILTER(WHERE change_kind='review_status' AND became_current) AS status_revision_count,
 count(*) FILTER(WHERE change_kind='metadata_only' AND became_current) AS metadata_revision_count
 FROM event_versions v2 WHERE v2.dataset_id=e.dataset_id AND v2.event_id=e.event_id"""
SELECT = f"""SELECT e.first_observed_at,e.unresolved_conflict,v.version_id,v.observed_at,
 v.normalized_payload,p.* FROM events e JOIN event_versions v
 ON (v.dataset_id=e.dataset_id AND v.event_id=e.event_id AND v.version_id=e.current_version_id)
 CROSS JOIN LATERAL ({COUNTS}) p """


def dto(row: Any) -> EventDTO:
    value = dict(row["normalized_payload"])
    for field in (
        "version_id",
        "observed_at",
        "first_observed_at",
        "unresolved_conflict",
        "parameter_revision_count",
        "status_revision_count",
        "metadata_revision_count",
    ):
        value[field] = row[field]
    return EventDTO.model_validate(value)


@app.get("/api/v1/events", response_model=EventsDTO)
def events(query: Annotated[EventQuery, Query()]) -> Any:
    w, s, e, n = map(float, query.bbox.split(","))
    normalized = NormalizedQuery.model_validate(
        {
            **query.model_dump(),
            "bbox": [w, s, e, n],
            "start": query.start.astimezone(UTC),
            "end": query.end.astimezone(UTC),
        }
    )
    params = {
        "d": settings.dataset_id,
        "start": query.start,
        "end": query.end,
        "w": w,
        "s": s,
        "e": e,
        "n": n,
        "mag": query.min_magnitude,
        "um": query.include_unknown_magnitude,
        "ud": query.include_unknown_depth,
        "lo": query.min_depth_km,
        "hi": query.max_depth_km,
    }
    where = """WHERE e.dataset_id=:d AND NOT e.is_deleted AND e.payload->>'event_type'='earthquake'
     AND e.origin_at>=:start AND e.origin_at<:end
     AND ST_Covers(ST_MakeEnvelope(:w,:s,:e,:n,4326),e.location)
     AND (e.magnitude>=:mag OR (:um AND e.magnitude IS NULL))
     AND ((e.depth_km IS NULL AND :ud) OR (e.depth_km IS NOT NULL
     AND (CAST(:lo AS double precision) IS NULL OR e.depth_km>=:lo)
     AND (CAST(:hi AS double precision) IS NULL OR e.depth_km<=:hi)))"""
    with db().connect().execution_options(isolation_level="REPEATABLE READ") as conn, conn.begin():
        ds = dataset(conn)
        signature = conn.execute(
            text("""SELECT count(*),max(ended_at) FROM ingest_runs
            WHERE dataset_id=:d"""),
            {"d": settings.dataset_id},
        ).one()
        key = digest(
            {
                "db": str(db().url),
                "dataset": settings.dataset_id,
                "manifest": ds["manifest_sha256"],
                "runs": [signature[0], str(signature[1])],
                "query": normalized.model_dump(mode="json"),
            }
        )
        with cache_lock:
            cached = event_cache.get(key)
        if cached is not None:
            return cached_response(cached)
        count = conn.scalar(text("SELECT count(*) FROM events e " + where), params)
        if count > 5000:
            raise HTTPException(
                422,
                {
                    "code": "too_many_events",
                    "message": "Persempit filter; batas 5000 kejadian.",
                    "details": {"count": count},
                },
            )
        rows = conn.execute(
            text(SELECT + where + " ORDER BY e.origin_at,e.event_id"), params
        ).mappings()
        result = [dto(row) for row in rows]
        cov = coverage(conn, settings.dataset_id, query.start, query.end)
    snapshot = digest(
        {
            "query": normalized.model_dump(mode="json"),
            "versions": [(x.event_id, x.version_id) for x in result],
        }
    )
    response = EventsDTO(
        dataset_id=settings.dataset_id,
        mode=settings.app_mode,
        snapshot_id=snapshot,
        generated_at=utcnow(),
        query=normalized,
        count=count,
        coverage=CoverageDTO.model_validate(cov),
        events=result,
    )
    body = response.model_dump_json().encode()
    timestamp = response.generated_at.isoformat().replace("+00:00", "Z").encode()
    body = body.replace(
        b'"generated_at":"' + timestamp + b'"', b'"generated_at":"__RESPONSE_TIME__"', 1
    )
    with cache_lock:
        event_cache[key] = body
        event_cache.move_to_end(key)
        while len(event_cache) > 4:
            event_cache.popitem(last=False)
    return cached_response(body)


@app.get("/api/v1/events/{event_id}", response_model=EventDTO)
def detail(event_id: str, version_id: int | None = None) -> Any:
    sql = (
        SELECT
        if version_id is None
        else SELECT.replace("v.version_id=e.current_version_id", "v.version_id=:v")
    )
    with db().connect() as conn:
        row = (
            conn.execute(
                text(sql + " WHERE e.dataset_id=:d AND e.event_id=:e"),
                {"d": settings.dataset_id, "e": event_id, "v": version_id},
            )
            .mappings()
            .first()
        )
        if not row:
            raise HTTPException(404)
        return dto(row)


@app.get("/api/v1/events/{event_id}/versions", response_model=VersionsDTO)
def versions(
    event_id: str,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    before_version_id: Annotated[int | None, Query(ge=1)] = None,
) -> Any:
    with db().connect() as conn:
        first = conn.scalar(
            text("SELECT first_observed_at FROM events WHERE dataset_id=:d AND event_id=:e"),
            {"d": settings.dataset_id, "e": event_id},
        )
        if not first:
            raise HTTPException(404)
        rows = (
            conn.execute(
                text("""SELECT version_id,source_updated_at,observed_at,change_kind,
            changed_fields,became_current FROM event_versions WHERE dataset_id=:d AND event_id=:e
            AND (CAST(:before AS bigint) IS NULL OR version_id<:before)
            ORDER BY version_id DESC LIMIT :limit"""),
                {
                    "d": settings.dataset_id,
                    "e": event_id,
                    "before": before_version_id,
                    "limit": limit + 1,
                },
            )
            .mappings()
            .all()
        )
        return {
            "event_id": event_id,
            "first_observed_at": first,
            "versions": [dict(x) for x in rows[:limit]],
            "next_cursor": rows[limit - 1]["version_id"] if len(rows) > limit else None,
        }


@app.get("/api/v1/source-status", response_model=SourceStatusDTO)
def status() -> Any:
    from datetime import timedelta

    with db().connect() as conn:
        ds = dataset(conn)
        state = dict(
            conn.execute(
                text("SELECT * FROM worker_state WHERE dataset_id=:d"), {"d": settings.dataset_id}
            )
            .mappings()
            .one()
        )
        count = conn.scalar(
            text("SELECT count(*) FROM events WHERE dataset_id=:d AND NOT is_deleted"),
            {"d": settings.dataset_id},
        )
        end = ds["snapshot_at"] or utcnow()
        begin = end - timedelta(days=30)
        if ds["manifest"]:
            from seismoscope.normalization.source import parse_instant

            begin = parse_instant(ds["manifest"]["capture_start"])
            end = parse_instant(ds["manifest"]["capture_end"])
        cov = coverage(conn, settings.dataset_id, begin, end)
        return {
            **state,
            "status": freshness(settings.app_mode, state, utcnow()),
            "mode": settings.app_mode,
            "snapshot_at": ds["snapshot_at"],
            "event_count": count,
            "coverage": cov,
        }
