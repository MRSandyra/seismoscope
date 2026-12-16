from pathlib import Path
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    app_mode: Literal["demo", "live"] = "demo"
    database_url: str = "postgresql+psycopg://localhost/seismoscope"
    storage_root: Path = Path("storage")
    demo_manifest: Path = Path("../data/demo/manifest.json")
    feed_interval_seconds: int = 60
    feed_force_refresh_seconds: int = 240
    raw_retention_hours: int = 24
    raw_storage_max_mib: int = 512
    event_limit: int = 5000
    study_bbox: str = "94,-12,142,7"
    acquisition_min_magnitude: float = 3.5

    @field_validator("study_bbox")
    @classmethod
    def fixed_bbox(cls, value: str) -> str:
        if value != "94,-12,142,7":
            raise ValueError("Scope changed: a new dataset/bootstrap is required")
        return value

    @field_validator("acquisition_min_magnitude")
    @classmethod
    def fixed_magnitude(cls, value: float) -> float:
        if value != 3.5:
            raise ValueError("Scope changed: a new dataset/bootstrap is required")
        return value

    @field_validator("feed_interval_seconds")
    @classmethod
    def no_flood(cls, value: int) -> int:
        if value < 60:
            raise ValueError("Feed interval must be >=60s")
        return value

    @property
    def dataset_id(self) -> str:
        return "demo-v1" if self.app_mode == "demo" else "live"


settings = Settings()
