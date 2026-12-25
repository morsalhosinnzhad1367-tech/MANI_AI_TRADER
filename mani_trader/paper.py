from dataclasses import dataclass, asdict
from datetime import datetime, timezone

@dataclass
class PaperAccount:
    starting_balance: float = 100.0
    cash: float = 100.0
    position: dict | None = None
    trades: list | None = None
    paused: bool = False
    pause_reason: str = ""
    last_candle: str | None = None
    day_key: str | None = None
    day_start_equity: float = 100.0

    def __post_init__(self):
        if self.trades is None:
            self.trades = []
        self.starting_balance = max(0.0, float(self.starting_balance))
        self.cash = max(0.0, float(self.cash))
        self.day_start_equity = max(0.0, float(self.day_start_equity))
        if not isinstance(self.trades, list):
            self.trades = []
        if self.position is not None and not isinstance(self.position, dict):
            self.position = None

    def equity(self, mark: float, fee_pct: float = 0.0) -> float:
        if not self.position:
            return self.cash
        qty = max(0.0, float(self.position.get("qty", 0.0)))
        fee = max(0.0, float(fee_pct)) / 100.0
        return self.cash + qty * float(mark) * (1.0 - fee)

    def close(self, price: float, fee_pct: float, reason: str, candle_id: str):
        p = self.position
        if not p:
            return 0.0
        exit_price = max(0.0, float(price))
        fee_rate = max(0.0, float(fee_pct)) / 100.0
        qty = max(0.0, float(p["qty"]))
        proceeds = qty * exit_price * (1.0 - fee_rate)
        pnl = proceeds - float(p["total_cost"])
        self.cash += proceeds
        self.trades.append({
            "time": datetime.now(timezone.utc).isoformat(),
            "candle": candle_id, "side": "SELL", "price": exit_price,
            "qty": qty, "pnl": pnl, "reason": reason,
        })
        self.trades = self.trades[-1000:]
        self.position = None
        return pnl

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict):
            raise ValueError("Invalid paper account data")
        allowed = {k: data[k] for k in cls.__dataclass_fields__ if k in data}
        return cls(**allowed)
