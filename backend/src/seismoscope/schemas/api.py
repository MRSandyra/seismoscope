import math
from datetime import datetime, timedelta
from typing import Literal

from pydantic import AwareDatetime, BaseModel, field_validator, model_validator


class EventQuery(BaseModel):
    start: AwareDatetime
    end: AwareDatetime
    bbox: str = "94,-12,142,7"
    min_magnitude: float = 3.5
    include_unknown_magnitude: bool = False
    min_depth_km: float | None = None
    max_depth_km: float | None = None
    include_unknown_depth: bool = True

    @field_validator("bbox")
    @classmethod
    def bounds(cls, value: str) -> str:
        try:
            w, s, e, n = map(float, value.split(","))
        except ValueError as exc:
            raise ValueError("bbox harus west,south,east,north") from exc
        if not (94 <= w < e <= 142 and -12 <= s < n <= 7):
            raise ValueError("bbox harus di dalam [94,-12,142,7]; antimeridian tidak didukung")
        return ",".join(str(x) for x in (w, s, e, n))

    @model_validator(mode="after")
    def ranges(self) -> "EventQuery":
        if not timedelta(0) < self.end - self.start <= timedelta(days=366):
            raise ValueError("Rentang waktu harus >0 dan ≤366 hari")
        if not math.isfinite(self.min_magnitude) or self.min_magnitude < 3.5:
            raise ValueError("Minimum magnitudo harus finite dan ≥3.5")
        for v in (self.min_depth_km, self.max_depth_km):
            if v is not None and (not math.isfinite(v) or not -100 <= v <= 1000):
                raise ValueError("Kedalaman harus -100..1000 km")
        if (
            self.min_depth_km is not None
            and self.max_depth_km is not None
            and self.min_depth_km > self.max_depth_km
        ):
            raise ValueError("Minimum kedalaman melebihi maksimum")
        return self


class EventDTO(BaseModel):
    event_id: str
    version_id: int
    longitude: float
    latitude: float
    depth_km: float | None
    magnitude: float | None
    magnitude_type: str | None
    place: str | None
    origin_at: datetime
    source_updated_at: datetime
    first_observed_at: datetime
    observed_at: datetime
    review_status: str | None
    source_url: str | None
    is_deleted: bool
    parameter_revision_count: int = 0
    status_revision_count: int = 0
    metadata_revision_count: int = 0
    unresolved_conflict: bool = False


class CoverageDTO(BaseModel):
    status: Literal["complete", "partial", "unknown"]
    complete_intervals: list[list[str]]
    gaps: list[list[str]]
    acquisition_min_magnitude: float = 3.5


class EventsDTO(BaseModel):
    dataset_id: str
    mode: Literal["demo", "live"]
    snapshot_id: str
    generated_at: datetime
    query: "NormalizedQuery"
    count: int
    truncated: bool = False
    coverage: CoverageDTO
    events: list[EventDTO]


class NormalizedQuery(BaseModel):
    start: AwareDatetime
    end: AwareDatetime
    bbox: list[float]
    min_magnitude: float
    include_unknown_magnitude: bool
    min_depth_km: float | None
    max_depth_km: float | None
    include_unknown_depth: bool


class VersionDTO(BaseModel):
    version_id: int
    source_updated_at: datetime
    observed_at: datetime
    change_kind: str
    changed_fields: list[str]
    became_current: bool


class VersionsDTO(BaseModel):
    event_id: str
    first_observed_at: datetime
    versions: list[VersionDTO]
    next_cursor: int | None


class ConfigDTO(BaseModel):
    application_name: str = "SeismoScope"
    mode: Literal["demo", "live"]
    dataset_id: str
    study_bbox: list[float] = [94, -12, 142, 7]
    acquisition_min_magnitude: float = 3.5
    snapshot_at: datetime | None
    capture_start: str | None = None
    capture_end: str | None = None
    default_timezone: str = "Asia/Jakarta"
    refresh_seconds: int = 30
    event_limit: int = 5000


class SourceStatusDTO(BaseModel):
    status: str
    mode: str
    dataset_id: str
    snapshot_at: datetime | None
    last_checked_at: datetime | None
    last_fetch_success_at: datetime | None
    last_validated_at: datetime | None
    last_complete_ingest_at: datetime | None
    source_generated_at: datetime | None
    heartbeat_at: datetime | None
    quality: str
    error_code: str | None
    next_allowed_at: datetime | None
    bootstrap_end: datetime | None
    bootstrap_cursor: datetime | None
    event_count: int
    coverage: CoverageDTO
