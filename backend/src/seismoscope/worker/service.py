import signal
import threading
import time
import uuid
from datetime import timedelta
from typing import Any

import structlog
from sqlalchemy import Engine, text

from seismoscope.config import settings
from seismoscope.db.connection import dataset_lock
from seismoscope.ingestion.history import acquire, chunks
from seismoscope.ingestion.http import CATALOG, FEED, SourceClient, SourceError
from seismoscope.ingestion.storage import maintain, store_raw
from seismoscope.normalization.source import utcnow
from seismoscope.repositories.events import ingest

log = structlog.get_logger()


def update(db: Engine, **values: Any) -> None:
    allowed = {
        "heartbeat_at",
        "started_at",
        "last_checked_at",
        "last_failure_at",
        "error_code",
        "next_allowed_at",
        "watermark",
        "full_reconciled_at",
        "bootstrap_end",
        "bootstrap_cursor",
        "last_validated_at",
    }
    if not values.keys() <= allowed:
        raise ValueError("Invalid state field")
    with db.begin() as conn:
        conn.execute(
            text(
                "UPDATE worker_state SET "
                + ",".join(f"{k}=:{k}" for k in values)
                + " WHERE dataset_id=:dataset"
            ),
            {**values, "dataset": settings.dataset_id},
        )


def feed_once(db: Engine, client: SourceClient) -> dict[str, Any]:
    update(db, last_checked_at=utcnow())
    result = client.fetch(FEED, conditional=True)
    if result.status == 304:
        update(db, last_validated_at=utcnow(), error_code=None)
        return {"status": "not_modified", "attempts": result.attempts}
    reference = store_raw(settings.storage_root, result.body)
    return ingest(db, settings.dataset_id, result, "feed", raw_reference=reference)


def backfill(
    db: Engine, client: SourceClient, start: Any, end: Any, updated_after: Any = None
) -> bool:
    success = True
    for a, b in chunks(start, end):
        for lo, hi, result, quality in acquire(client, a, b, updated_after):
            reference = store_raw(settings.storage_root, result.body)
            outcome = ingest(
                db,
                settings.dataset_id,
                result,
                "catalog",
                (lo, hi),
                quality,
                raw_reference=reference,
            )
            success = success and outcome["status"] == "success"
            log.info("catalog_ingest", **outcome)
    return success


def run(db: Engine) -> None:
    if settings.app_mode != "live":
        raise RuntimeError("worker is only allowed in APP_MODE=live")
    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    with dataset_lock(db, settings.dataset_id):
        now = utcnow()
        with db.connect() as conn:
            state = (
                conn.execute(
                    text("SELECT * FROM worker_state WHERE dataset_id=:d"),
                    {"d": settings.dataset_id},
                )
                .mappings()
                .one()
            )
        end = state["bootstrap_end"] or now
        cursor = state["bootstrap_cursor"] or end - timedelta(days=30)
        watermark = state["watermark"] or end - timedelta(hours=1)
        full = state["full_reconciled_at"] or now
        update(db, started_at=now, heartbeat_at=now, bootstrap_end=end, bootstrap_cursor=cursor)
        next_feed = now
        client = SourceClient()
        client.next_allowed_at = state["next_allowed_at"]
        try:
            while not stop.is_set():
                now = utcnow()
                update(db, heartbeat_at=now)
                if client.next_allowed_at and now < client.next_allowed_at:
                    stop.wait(1)
                    continue
                try:
                    job_kind = "feed" if now >= next_feed else "catalog"
                    tick = time.perf_counter()
                    if now >= next_feed:
                        next_feed = now + timedelta(seconds=settings.feed_interval_seconds)
                        log.info("feed_ingest", **feed_once(db, client))
                    elif cursor < end:
                        hi = min(cursor + timedelta(days=1), end)
                        if backfill(db, client, cursor, hi):
                            cursor = hi
                            update(db, bootstrap_cursor=cursor)
                            if cursor == end:
                                full = utcnow()
                                update(db, full_reconciled_at=full)
                        else:
                            client.next_allowed_at = utcnow() + timedelta(seconds=60)
                            update(
                                db,
                                next_allowed_at=client.next_allowed_at,
                                error_code="catalog_partial_or_overflow",
                            )
                    elif now - full >= timedelta(days=1):
                        # One day per scheduler turn, so feed has priority between bounded requests.
                        cursor, end = now - timedelta(days=30), now
                        update(db, bootstrap_cursor=cursor, bootstrap_end=end)
                    elif now - watermark >= timedelta(hours=1):
                        job_end = now
                        # Feed check is interleaved between historical daily chunks.
                        success = True
                        for lo, hi in chunks(now - timedelta(days=30), now):
                            if stop.is_set():
                                success = False
                                break
                            if utcnow() >= next_feed:
                                log.info("feed_ingest", **feed_once(db, client))
                                next_feed = utcnow() + timedelta(seconds=60)
                            success = (
                                backfill(db, client, lo, hi, watermark - timedelta(minutes=10))
                                and success
                            )
                            update(db, heartbeat_at=utcnow())
                        if success:
                            watermark = job_end
                            update(db, watermark=watermark)
                        else:
                            client.next_allowed_at = utcnow() + timedelta(seconds=60)
                            update(
                                db,
                                next_allowed_at=client.next_allowed_at,
                                error_code="catalog_partial_or_overflow",
                            )
                    else:
                        stop.wait(1)
                except SourceError as exc:
                    run_id = str(uuid.uuid4())
                    elapsed = (time.perf_counter() - tick) * 1000
                    with db.begin() as conn:
                        conn.execute(
                            text("""INSERT INTO ingest_runs(run_id,dataset_id,job_kind,started_at,
                            ended_at,status,url,http_status,error_code,elapsed_ms)
                            VALUES(:r,:d,:k,:s,:e,'failed',:u,:h,:code,:elapsed)"""),
                            {
                                "r": run_id,
                                "d": settings.dataset_id,
                                "k": job_kind,
                                "s": now,
                                "e": utcnow(),
                                "u": FEED if job_kind == "feed" else CATALOG,
                                "h": exc.status,
                                "code": exc.code,
                                "elapsed": elapsed,
                            },
                        )
                    cooldown = exc.retry_at or utcnow() + timedelta(seconds=60)
                    client.next_allowed_at = cooldown
                    update(
                        db,
                        last_failure_at=utcnow(),
                        error_code=exc.code,
                        next_allowed_at=cooldown,
                    )
                    log.warning(
                        "source_failure",
                        run_id=run_id,
                        elapsed_ms=elapsed,
                        counts={},
                        error_code=exc.code,
                        http_status=exc.status,
                    )
                    stop.wait(1)
                maintain(
                    settings.storage_root,
                    settings.raw_retention_hours,
                    settings.raw_storage_max_mib,
                    db,
                )
        finally:
            client.close()
