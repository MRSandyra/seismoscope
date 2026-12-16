from datetime import timedelta

import httpx
import pytest
import respx

from seismoscope.ingestion.history import acquire
from seismoscope.ingestion.http import CATALOG, FEED, SourceClient, SourceError, retry_after
from seismoscope.normalization.source import epoch, utcnow


def body(features=None):
    features = features or []
    return {
        "type": "FeatureCollection",
        "metadata": {"status": 200, "generated": 1700000000000, "count": len(features)},
        "features": features,
    }


@respx.mock
def test_conditional_and_empty():
    route = respx.get(FEED).mock(
        side_effect=[httpx.Response(200, json=body(), headers={"ETag": "x"}), httpx.Response(304)]
    )
    client = SourceClient()
    client.fetch(FEED)
    assert client.fetch(FEED, conditional=True).status == 304
    assert route.calls[1].request.headers["if-none-match"] == "x"
    client.close()


@respx.mock
@pytest.mark.parametrize(
    "status,code",
    [(304, "uncached_304"), (403, "http_rejected"), (400, "http_rejected"), (429, "rate_limited")],
)
def test_no_retry(status, code):
    route = respx.get(FEED).respond(status, headers={"Retry-After": "120"})
    with pytest.raises(SourceError, match=code):
        SourceClient().fetch(FEED)
    assert route.call_count == 1


@respx.mock
def test_retry_limit(monkeypatch):
    monkeypatch.setattr("seismoscope.ingestion.http.time.sleep", lambda _: None)
    route = respx.get(FEED).respond(503)
    with pytest.raises(SourceError, match="upstream_5xx"):
        SourceClient().fetch(FEED)
    assert route.call_count == 3


@respx.mock
def test_timeout_is_bounded(monkeypatch):
    monkeypatch.setattr("seismoscope.ingestion.http.time.sleep", lambda _: None)
    route = respx.get(FEED).mock(side_effect=httpx.ReadTimeout("synthetic timeout"))
    with pytest.raises(SourceError, match="network_error"):
        SourceClient().fetch(FEED)
    assert route.call_count == 3


@respx.mock
def test_uncached_304_next_request_is_unconditional():
    route = respx.get(FEED).mock(
        side_effect=[httpx.Response(304), httpx.Response(200, json=body())]
    )
    client = SourceClient()
    with pytest.raises(SourceError, match="uncached_304"):
        client.fetch(FEED, conditional=True)
    assert client.fetch(FEED, conditional=True).status == 200
    assert "if-none-match" not in route.calls[1].request.headers


@respx.mock
def test_contract_and_stream_limits():
    route = respx.get(FEED)
    route.respond(200, text="<html>Error</html>")
    with pytest.raises(SourceError, match="invalid_content_type"):
        SourceClient().fetch(FEED)
    route.respond(200, json={"error": "invalid"})
    with pytest.raises(SourceError, match="invalid_contract"):
        SourceClient().fetch(FEED)
    route.respond(200, json=body())
    with pytest.raises(SourceError, match="body_too_large"):
        SourceClient(max_bytes=10).fetch(FEED)
    route.respond(302, headers={"location": "http://evil.example/feed"})
    with pytest.raises(SourceError, match="forbidden_redirect"):
        SourceClient().fetch(FEED)


def test_retry_dates():
    now = epoch(1700000000000)
    assert (retry_after("120", now) - now).total_seconds() == 120
    assert (retry_after("99999", now) - now).total_seconds() == 900
    assert (retry_after("Tue, 14 Nov 2023 22:15:20 GMT", now) - now).total_seconds() == 120


@respx.mock
def test_splitting_and_overflow(feature):
    respx.get(CATALOG).mock(
        side_effect=[
            httpx.Response(200, json=body([feature] * 1000)),
            httpx.Response(200, json=body()),
            httpx.Response(204),
        ]
    )
    now = utcnow()
    parts = list(acquire(SourceClient(), now, now + timedelta(seconds=2)))
    assert [x[3] for x in parts] == ["complete", "complete"]
    assert parts[0][1] == parts[1][0]
    respx.get(CATALOG).respond(200, json=body([feature] * 1000))
    assert list(acquire(SourceClient(), now, now + timedelta(seconds=1)))[0][3] == "overflow"
