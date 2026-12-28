from dataclasses import dataclass
import pandas as pd


@dataclass(frozen=True)
class Signal:
    action: str
    reason: str
    score: int
    close: float
    atr: float


def evaluate_signal(df: pd.DataFrame) -> Signal:
    if len(df) < 40:
        return Signal("HOLD", "Insufficient candles", 0, float(df.iloc[-1]["close"]), 0.0)

    cur, prev = df.iloc[-1], df.iloc[-2]
    required = [cur["ema_fast"], cur["ema_slow"], cur["rsi"], cur["atr"], cur["volume_sma"]]
    if any(pd.isna(v) for v in required):
        return Signal("HOLD", "Indicators warming up", 0, float(cur["close"]), 0.0)

    cross_up = prev["ema_fast"] <= prev["ema_slow"] and cur["ema_fast"] > cur["ema_slow"]
    cross_down = prev["ema_fast"] >= prev["ema_slow"] and cur["ema_fast"] < cur["ema_slow"]
    trend_up = cur["ema_fast"] > cur["ema_slow"]
    volume_ok = cur["volume"] >= 0.8 * cur["volume_sma"]
    rsi_ok = 45 <= cur["rsi"] <= 68
    price_reclaimed_fast_ema = prev["close"] <= prev["ema_fast"] and cur["close"] > cur["ema_fast"]

    score = (
        (30 if trend_up else 0)
        + (25 if cross_up else 0)
        + (20 if rsi_ok else 0)
        + (15 if volume_ok else 0)
        + (10 if cur["close"] > cur["ema_fast"] else 0)
    )

    if cross_down:
        return Signal("EXIT", "EMA bearish crossover", 0, float(cur["close"]), float(cur["atr"]))
    if cur["rsi"] >= 76:
        return Signal("EXIT", "RSI overbought exit filter", 0, float(cur["close"]), float(cur["atr"]))

    # Entry on a fresh bullish EMA cross OR a pullback reclaim while the
    # broader EMA trend remains bullish. This avoids requiring a rare exact
    # EMA cross as the only possible entry trigger.
    fresh_bullish_setup = cross_up or (trend_up and price_reclaimed_fast_ema)
    if fresh_bullish_setup and rsi_ok and volume_ok and cur["atr"] > 0 and cur["close"] > cur["ema_fast"]:
        reason = "EMA bullish crossover + RSI + volume" if cross_up else "Bullish trend pullback reclaim + RSI + volume"
        return Signal("BUY", reason, score, float(cur["close"]), float(cur["atr"]))

    if not trend_up:
        reason = "No bullish EMA trend"
    elif not rsi_ok:
        reason = "RSI outside entry range"
    elif not volume_ok:
        reason = "Volume confirmation missing"
    else:
        reason = "Waiting for fresh EMA cross or pullback reclaim"
    return Signal("HOLD", reason, score, float(cur["close"]), float(cur["atr"]))
