from dataclasses import dataclass

@dataclass(frozen=True)
class Settings:
    symbol: str = "BTC/USDT"
    timeframe: str = "15m"
    starting_balance: float = 100.0
    risk_per_trade_pct: float = 0.5
    max_daily_loss_pct: float = 2.0
    fee_pct: float = 0.1
    slippage_pct: float = 0.05
    refresh_seconds: int = 60
    paper_mode: bool = True

    def validate(self):
        if self.symbol not in {"BTC/USDT", "ETH/USDT", "SOL/USDT", "BNB/USDT"}:
            raise ValueError("Unsupported symbol")
        if self.timeframe not in {"5m", "15m", "1h", "4h"}:
            raise ValueError("Unsupported timeframe")
        if self.starting_balance < 10:
            raise ValueError("Starting balance must be at least 10 USDT")
        if not 0.1 <= self.risk_per_trade_pct <= 1.0:
            raise ValueError("Risk per trade must be between 0.1% and 1.0%")
        if not 0.5 <= self.max_daily_loss_pct <= 5.0:
            raise ValueError("Daily loss limit must be between 0.5% and 5%")
        if not 0 <= self.fee_pct <= 1 or not 0 <= self.slippage_pct <= 1:
            raise ValueError("Fee and slippage must be between 0% and 1%")
        if self.refresh_seconds not in {30, 60, 120, 300}:
            raise ValueError("Unsupported refresh interval")
        if self.paper_mode is not True:
            raise ValueError("This build is paper-trading only")
        return self
