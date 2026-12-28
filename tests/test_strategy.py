import pandas as pd

from mani_trader.strategy import evaluate_signal


def make_frame():
    rows = []
    for i in range(40):
        rows.append({
            "close": 100.0,
            "ema_fast": 99.0,
            "ema_slow": 98.0,
            "rsi": 55.0,
            "atr": 1.0,
            "volume": 100.0,
            "volume_sma": 100.0,
        })
    return pd.DataFrame(rows)


def test_buy_on_bullish_pullback_reclaim():
    frame = make_frame()
    frame.loc[38, "close"] = 98.5
    frame.loc[38, "ema_fast"] = 99.0
    frame.loc[39, "close"] = 100.0
    frame.loc[39, "ema_fast"] = 99.0
    frame.loc[39, "ema_slow"] = 98.0

    signal = evaluate_signal(frame)

    assert signal.action == "BUY"
    assert "pullback reclaim" in signal.reason


def test_hold_when_no_fresh_entry_trigger():
    frame = make_frame()
    frame.loc[38, "close"] = 100.0
    frame.loc[39, "close"] = 101.0

    signal = evaluate_signal(frame)

    assert signal.action == "HOLD"
    assert "fresh EMA cross or pullback reclaim" in signal.reason
