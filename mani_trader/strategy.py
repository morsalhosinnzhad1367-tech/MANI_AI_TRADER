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
    volume_ok = cur["volume"] >= 0.8 * cur["volume_sma"]
    score = (40 if cross_up else 0) + (25 if 45 <= cur["rsi"] <= 68 else 0) + (20 if volume_ok else 0) + (15 if cur["ema_fast"] > cur["ema_slow"] else 0)
    if cross_down:
        return Signal("EXIT", "EMA bearish crossover", 0, float(cur["close"]), float(cur["atr"]))
    if cur["rsi"] >= 76:
        return Signal("EXIT", "RSI overbought exit filter", 0, float(cur["close"]), float(cur["atr"]))
    if cross_up and 45 <= cur["rsi"] <= 68 and volume_ok and cur["atr"] > 0:
        return Signal("BUY", "EMA crossover + RSI + volume confirmation", score, float(cur["close"]), float(cur["atr"]))
    return Signal("HOLD", "No complete entry setup", score, float(cur["close"]), float(cur["atr"]))
