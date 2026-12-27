import pandas as pd
import pytest

from mani_trader import market


class FakeResponse:
    def __init__(self, status_code=200, payload=None):
        self.status_code = status_code
        self.payload = payload if payload is not None else []

    def json(self):
        return self.payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


def test_fetch_ohlcv_uses_official_public_market_data_endpoint(monkeypatch):
    rows = []
    start = 1_767_000_000_000
    for i in range(60):
        rows.append([start + i * 900_000, "100", "102", "99", "101", "12"])

    seen = {}

    def fake_get(url, params, timeout, headers):
        seen.update(url=url, params=params, timeout=timeout, headers=headers)
        return FakeResponse(200, rows)

    monkeypatch.setattr(market.requests, "get", fake_get)
    frame = market.fetch_ohlcv("BTC/USDT", "15m", 500)

    assert seen["url"] == market.BINANCE_MARKET_DATA_URL
    assert seen["params"] == {"symbol": "BTCUSDT", "interval": "15m", "limit": 500}
    assert len(frame) == 60
    assert frame.iloc[-1]["close"] == 101
    assert str(frame["timestamp"].dtype).startswith("datetime64[ns, UTC]")


def test_http_451_is_reported_without_endpoint_fallback(monkeypatch):
    seen = []

    def fake_get(url, **kwargs):
        seen.append(url)
        return FakeResponse(451, [])

    monkeypatch.setattr(market.requests, "get", fake_get)
    with pytest.raises(RuntimeError, match="HTTP 451"):
        market.fetch_ohlcv("BTC/USDT", "15m", 500)

    assert seen == [market.BINANCE_MARKET_DATA_URL]
