import email.utils
import hashlib
import json
import random
import time
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import urlparse

import httpx

from seismoscope.config import settings
from seismoscope.normalization.source import envelope, normalize, utcnow

FEED = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson"
CATALOG = "https://earthquake.usgs.gov/fdsnws/event/1/query"


class SourceError(Exception):
    def __init__(self, code: str, status: int | None = None, retry_at: datetime | None = None):
        super().__init__(code)
        self.code, self.status, self.retry_at = code, status, retry_at


def retry_after(value: str, now: datetime) -> datetime:
    try:
        delay = float(value)
    except ValueError:
        try:
            dt = email.utils.parsedate_to_datetime(value).astimezone(UTC)
            delay = (dt - now).total_seconds()
        except (ValueError, TypeError):
            delay = 60
    return now + timedelta(seconds=max(1, min(delay, 900)))


@dataclass
class Fetch:
    url: str
    status: int
    body: bytes
    data: dict[str, Any] | None
    headers: dict[str, str]
    fetched_at: datetime
    attempts: int

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.body).hexdigest()


class SourceClient:
    def __init__(self, client: httpx.Client | None = None, max_bytes: int = 32 * 1024 * 1024):
        self.client = client or httpx.Client(
            timeout=httpx.Timeout(connect=5, read=30, write=10, pool=5),
            headers={"User-Agent": "SeismoScope/0.1.0"},
            follow_redirects=False,
        )
        self.max_bytes = max_bytes
        self.cache: dict[str, Fetch] = {}
        self.next_allowed_at: datetime | None = None

    def close(self) -> None:
        self.client.close()

    def fetch(
        self, url: str, params: dict[str, Any] | None = None, conditional: bool = False
    ) -> Fetch:
        if self.next_allowed_at and utcnow() < self.next_allowed_at:
            raise SourceError("rate_limited", 429, self.next_allowed_at)
        parsed = urlparse(url)
        if (
            parsed.scheme != "https"
            or parsed.hostname != "earthquake.usgs.gov"
            or parsed.port not in (None, 443)
            or parsed.username
        ):
            raise SourceError("forbidden_host")
        key = str(httpx.URL(url, params=params))
        cached = self.cache.get(key)
        headers = {}
        if (
            conditional
            and cached
            and (utcnow() - cached.fetched_at).total_seconds()
            < min(240, settings.feed_force_refresh_seconds)
        ):
            for src, dst in (("etag", "If-None-Match"), ("last-modified", "If-Modified-Since")):
                if src in cached.headers:
                    headers[dst] = cached.headers[src]
        for attempt in range(1, 4):
            try:
                target = key
                for redirects in range(4):
                    with self.client.stream("GET", target, headers=headers) as response:
                        status = response.status_code
                        public_headers = {
                            k: response.headers[k]
                            for k in ("date", "etag", "last-modified", "content-type")
                            if k in response.headers
                        }
                        if status in (301, 302, 303, 307, 308):
                            redirect = response.url.join(response.headers.get("location", ""))
                            if (
                                redirect.scheme != "https"
                                or redirect.host != "earthquake.usgs.gov"
                                or redirect.port not in (None, 443)
                                or redirects == 3
                            ):
                                raise SourceError("forbidden_redirect", status)
                            target = str(redirect)
                            continue
                        if status == 429:
                            self.next_allowed_at = retry_after(
                                response.headers.get("retry-after", "60"), utcnow()
                            )
                            raise SourceError("rate_limited", 429, self.next_allowed_at)
                        if status >= 500:
                            raise SourceError("upstream_5xx", status)
                        if status == 304:
                            if not cached:
                                raise SourceError("uncached_304", 304)
                            return Fetch(
                                str(response.url),
                                status,
                                b"",
                                None,
                                public_headers,
                                utcnow(),
                                attempt,
                            )
                        if status == 204 and url == CATALOG:
                            return Fetch(
                                str(response.url),
                                status,
                                b"",
                                None,
                                public_headers,
                                utcnow(),
                                attempt,
                            )
                        if status != 200:
                            raise SourceError("http_rejected", status)
                        if "json" not in response.headers.get("content-type", ""):
                            raise SourceError("invalid_content_type", status)
                        body = bytearray()
                        for chunk in response.iter_bytes():
                            body.extend(chunk)
                            if len(body) > self.max_bytes:
                                raise SourceError("body_too_large", status)
                        try:
                            data = json.loads(body)
                            envelope(data)
                        except (ValueError, TypeError, OverflowError) as exc:
                            raise SourceError("invalid_contract", status) from exc
                        result = Fetch(
                            str(response.url),
                            status,
                            bytes(body),
                            data,
                            public_headers,
                            utcnow(),
                            attempt,
                        )
                        # Cache only operational feed, never retain every historical body in RAM.
                        if url == FEED:
                            try:
                                for feature in data["features"]:
                                    normalize(feature)
                            except (ValueError, TypeError, OverflowError):
                                self.cache.pop(key, None)
                            else:
                                self.cache[key] = result
                        return result
                raise SourceError("redirect_limit")
            except (httpx.TimeoutException, httpx.NetworkError) as exc:
                if attempt == 3:
                    raise SourceError("network_error") from exc
            except SourceError as exc:
                if exc.code != "upstream_5xx" or attempt == 3:
                    raise
            time.sleep(2 ** (attempt - 1) + random.uniform(0, 0.25))
        raise SourceError("attempts_exhausted")
