import pandas as pd
from mani_trader.config import Settings
from mani_trader.engine import process_closed_candle
from mani_trader.paper import PaperAccount

def candles(open_, high, low, close):
    rows = []
    for i in range(40):
        rows.append({
            "timestamp": pd.Timestamp("2026-01-01", tz="UTC") + pd.Timedelta(minutes=15*i),
            "open": open_ if i == 39 else close,
            "high": high if i == 39 else close + 1,
            "low": low if i == 39 else close - 1,
            "close": close, "volume": 100, "ema_fast": 2.0, "ema_slow": 1.0,
            "rsi": 55.0, "atr": 1.0, "volume_sma": 100.0,
        })
    return pd.DataFrame(rows)

def test_stop_gap_fills_at_open():
    account = PaperAccount(starting_balance=100, cash=49.95,
        position={"qty": 1, "entry": 50, "stop": 95, "target": 110,
                  "total_cost": 50.05, "opened_candle": "old"},
        day_key="2026-01-01", day_start_equity=100)
    frame = candles(open_=90, high=94, low=89, close=92)
    result = process_closed_candle(account, frame, Settings(), "new-candle", "2026-01-01")
    assert account.position is None
    assert account.trades[-1]["price"] == 90
    assert "gap-stop" in result

def test_stop_wins_if_both_levels_touched():
    account = PaperAccount(starting_balance=100, cash=49.95,
        position={"qty": 1, "entry": 50, "stop": 95, "target": 105,
                  "total_cost": 50.05, "opened_candle": "old"},
        day_key="2026-01-01", day_start_equity=100)
    frame = candles(open_=100, high=106, low=94, close=101)
    result = process_closed_candle(account, frame, Settings(), "new-candle", "2026-01-01")
    assert account.position is None
    assert account.trades[-1]["price"] == 95
    assert "stop" in result.lower()

def test_rsi_handles_zero_losses_and_flat_market():
    from mani_trader.indicators import add_indicators
    rising = pd.DataFrame({
        "timestamp": pd.date_range("2026-01-01", periods=50, freq="15min", tz="UTC"),
        "open": [float(i + 1) for i in range(50)],
        "high": [float(i + 1.5) for i in range(50)],
        "low": [float(i + 0.5) for i in range(50)],
        "close": [float(i + 1) for i in range(50)], "volume": [100.0] * 50})
    assert add_indicators(rising)["rsi"].iloc[-1] == 100.0
    flat = rising.copy()
    for col in ["open", "high", "low", "close"]:
        flat[col] = 100.0
    assert add_indicators(flat)["rsi"].iloc[-1] == 50.0
