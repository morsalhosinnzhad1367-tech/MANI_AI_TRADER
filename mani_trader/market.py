import pandas as pd
import requests

COLUMNS = ["timestamp", "open", "high", "low", "close", "volume"]
BINANCE_MARKET_DATA_URL = "https://data-api.binance.vision/api/v3/klines"


def fetch_ohlcv(symbol: str, timeframe: str, limit: int = 500) -> pd.DataFrame:
    """Fetch public spot candles from Binance's documented market-data-only host.

    This endpoint is read-only and does not require credentials. If the provider
    denies access (for example HTTP 451), the error is surfaced; the app does not
    rotate IPs, use a VPN relay, or try alternate Binance trading endpoints.
    """
    if timeframe not in {"5m", "15m", "1h", "4h"}:
        raise ValueError(f"Unsupported timeframe: {timeframe}")
    if "/" not in symbol:
        raise ValueError(f"Invalid symbol: {symbol}")

    params = {
        "symbol": symbol.replace("/", "").upper(),
        "interval": timeframe,
        "limit": max(60, min(int(limit), 1000)),
    }
    try:
        response = requests.get(
            BINANCE_MARKET_DATA_URL,
            params=params,
            timeout=(5, 20),
            headers={"User-Agent": "MANI-AI-TRADER-Paper/2.1"},
        )
    except requests.RequestException as exc:
        raise RuntimeError(f"اتصال به منبع داده عمومی برقرار نشد: {exc}") from exc

    if response.status_code == 451:
        raise RuntimeError(
            "Binance Market Data Only پاسخ HTTP 451 داد. این سرویس دسترسی را "
            "برای محل/شبکه اجرای برنامه مجاز نمی‌داند؛ محدودیت را دور نمی‌زنیم. "
            "برای ادامه باید منبع داده مستقل و مجاز انتخاب و جداگانه اعتبارسنجی شود."
        )
    if response.status_code in {403, 429}:
        raise RuntimeError(
            f"منبع داده عمومی Binance درخواست را با HTTP {response.status_code} رد کرد."
        )
    try:
        response.raise_for_status()
        rows = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise RuntimeError(f"پاسخ نامعتبر از منبع داده بازار: {exc}") from exc

    if not isinstance(rows, list) or not rows:
        raise RuntimeError("منبع بازار کندل معتبری برنگرداند.")

    parsed = []
    for row in rows:
        if not isinstance(row, list) or len(row) < 6:
            continue
        parsed.append(row[:6])
    if len(parsed) < 60:
        raise RuntimeError("تعداد کندل‌های دریافتی برای تحلیل کافی نیست.")

    df = pd.DataFrame(parsed, columns=COLUMNS)
    df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms", utc=True)
    for col in ["open", "high", "low", "close", "volume"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = (
        df.dropna()
        .drop_duplicates("timestamp")
        .sort_values("timestamp")
        .reset_index(drop=True)
    )
    if (df[["open", "high", "low", "close"]] <= 0).any().any():
        raise RuntimeError("داده بازار شامل قیمت نامعتبر است.")
    return df
