from datetime import datetime, timezone
from .paper import PaperAccount
from .risk import build_position_plan
from .strategy import evaluate_signal

def process_closed_candle(account: PaperAccount, candles, settings, candle_id: str, day_key: str):
    if account.last_candle == candle_id:
        return "Closed candle already processed."
    current = candles.iloc[-1]
    price, candle_open = float(current["close"]), float(current["open"])
    candle_low, candle_high = float(current["low"]), float(current["high"])
    signal = evaluate_signal(candles)
    if account.day_key != day_key:
        account.day_key = day_key
        account.day_start_equity = account.equity(price, settings.fee_pct)
        if account.pause_reason == "Daily loss limit":
            account.paused, account.pause_reason = False, ""
    if account.position:
        pos = account.position
        stop, target = float(pos["stop"]), float(pos["target"])
        if candle_open <= stop:
            pnl = account.close(candle_open, settings.fee_pct, "Stop loss gap", candle_id)
            account.last_candle = candle_id
            return f"Position closed at gap-stop. P/L {pnl:+.4f} USDT"
        if candle_open >= target:
            pnl = account.close(candle_open, settings.fee_pct, "Take profit gap", candle_id)
            account.last_candle = candle_id
            return f"Position closed at gap-target. P/L {pnl:+.4f} USDT"
        if candle_low <= stop:
            pnl = account.close(stop, settings.fee_pct, "Stop loss", candle_id)
            account.last_candle = candle_id
            return f"Position closed at stop. P/L {pnl:+.4f} USDT"
        if candle_high >= target:
            pnl = account.close(target, settings.fee_pct, "Take profit", candle_id)
            account.last_candle = candle_id
            return f"Position closed at target. P/L {pnl:+.4f} USDT"
        if signal.action == "EXIT":
            pnl = account.close(price, settings.fee_pct, signal.reason, candle_id)
            account.last_candle = candle_id
            return f"Position closed by signal. P/L {pnl:+.4f} USDT"
    equity = account.equity(price, settings.fee_pct)
    day_loss_pct = max(0.0, (account.day_start_equity - equity) / max(account.day_start_equity, 1e-9) * 100)
    if day_loss_pct >= settings.max_daily_loss_pct:
        account.paused, account.pause_reason = True, "Daily loss limit"
        account.last_candle = candle_id
        return "Daily loss limit reached; new entries disabled until the next UTC day."
    if account.paused:
        account.last_candle = candle_id
        return "Paper engine is paused."
    account.last_candle = candle_id
    if account.position is None and signal.action == "BUY":
        plan = build_position_plan(equity, account.cash, price, signal.atr, settings.risk_per_trade_pct, settings.fee_pct, settings.slippage_pct)
        if plan:
            fee = plan.quantity * plan.entry * settings.fee_pct / 100
            total_cost = plan.quantity * plan.entry + fee
            if total_cost <= account.cash + 1e-9:
                account.cash = max(0.0, account.cash - total_cost)
                account.position = {"qty": plan.quantity, "entry": plan.entry, "stop": plan.stop, "target": plan.target, "total_cost": total_cost, "opened_candle": candle_id}
                account.trades.append({"time": datetime.now(timezone.utc).isoformat(), "candle": candle_id, "side": "BUY", "price": plan.entry, "qty": plan.quantity, "pnl": 0.0, "reason": signal.reason})
                account.trades = account.trades[-1000:]
                return f"Paper BUY | score {signal.score}/100 | entry {plan.entry:.4f}"
    return f"{signal.action}: {signal.reason} | score {signal.score}/100"
