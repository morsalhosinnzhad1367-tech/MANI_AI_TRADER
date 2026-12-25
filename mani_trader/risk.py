from dataclasses import dataclass

@dataclass(frozen=True)
class PositionPlan:
    quantity: float
    entry: float
    stop: float
    target: float
    estimated_risk: float

def build_position_plan(equity: float, cash: float, price: float, atr: float,
                        risk_pct: float, fee_pct: float, slippage_pct: float,
                        reward_risk: float = 2.0) -> PositionPlan | None:
    if min(equity, cash, price, atr) <= 0:
        return None
    fee = fee_pct / 100
    slip = slippage_pct / 100
    entry = price * (1 + slip)
    stop_distance = max(1.5 * atr, entry * 0.005)
    stop = entry - stop_distance
    target = entry + reward_risk * stop_distance
    if stop <= 0:
        return None
    unit_risk = stop_distance + entry * fee + stop * fee + entry * slip + stop * slip
    risk_budget = equity * risk_pct / 100
    qty_risk = risk_budget / unit_risk
    qty_cash = cash / (entry * (1 + fee))
    qty = min(qty_risk, qty_cash)
    if qty <= 0 or qty * entry < 6:
        return None
    return PositionPlan(qty, entry, stop, target, qty * unit_risk)
