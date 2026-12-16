from datetime import datetime
from typing import Any


def freshness(mode: str, state: dict[str, Any], now: datetime) -> str:
    if mode == "demo":
        return "snapshot"
    generated, validated = state.get("source_generated_at"), state.get("last_validated_at")
    if not generated or not validated:
        return "unknown"
    source_age = (now - generated).total_seconds()
    if source_age < -120:
        return "clock_error"
    check_age = (now - validated).total_seconds()
    heartbeat = state.get("heartbeat_at")
    if not heartbeat or (now - heartbeat).total_seconds() > 180:
        return "stale"
    if not state.get("last_complete_ingest_at"):
        started = state.get("started_at", validated)
        if (now - started).total_seconds() > 180:
            return "stale"
    if check_age <= 180 and source_age <= 300:
        return "fresh"
    return "delayed" if check_age <= 900 and source_age <= 900 else "stale"
