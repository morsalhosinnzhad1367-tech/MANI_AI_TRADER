import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import streamlit as st
from streamlit_autorefresh import st_autorefresh

from mani_trader.config import Settings
from mani_trader.market import fetch_ohlcv
from mani_trader.indicators import add_indicators
from mani_trader.paper import PaperAccount
from mani_trader.engine import process_closed_candle

ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "config.json"
STATE_PATH = ROOT / "paper_state.json"
DEFAULT = asdict(Settings())


def read_json(path, default):
    try:
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else default.copy()
    except (OSError, ValueError, TypeError):
        return default.copy()


def write_json(path, data):
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    tmp.replace(path)


st.set_page_config(page_title="MANI TRADER V2", page_icon="📈", layout="wide")
st.markdown("<style>html,body,[class*='css']{direction:rtl;text-align:right}</style>", unsafe_allow_html=True)
st.title("📈 MANI TRADER — نسخه ۲ توسعه‌ای")
st.warning("فقط Paper Trading؛ هیچ سفارش واقعی ارسال نمی‌شود. نتایج آزمایشی تضمین‌کننده سود آینده نیستند.")
st.caption("Founder: Morsal Hosseinnezhad | AI-assisted development")

raw = read_json(CONFIG_PATH, DEFAULT)
try:
    settings = Settings(**{k: raw.get(k, v) for k, v in DEFAULT.items()}).validate()
except Exception as exc:
    st.error(f"تنظیمات نامعتبر است: {exc}")
    st.stop()

state_data = read_json(STATE_PATH, {})
account = (
    PaperAccount.from_dict(state_data)
    if state_data
    else PaperAccount(
        starting_balance=settings.starting_balance,
        cash=settings.starting_balance,
        day_start_equity=settings.starting_balance,
    )
)

with st.sidebar:
    st.header("تنظیمات آزمایشی")
    with st.form("settings"):
        symbol = st.selectbox("دارایی", ["BTC/USDT", "ETH/USDT", "SOL/USDT", "BNB/USDT"], index=["BTC/USDT", "ETH/USDT", "SOL/USDT", "BNB/USDT"].index(settings.symbol))
        timeframe = st.selectbox("تایم‌فریم", ["5m", "15m", "1h", "4h"], index=["5m", "15m", "1h", "4h"].index(settings.timeframe))
        risk = st.slider("ریسک هر معامله (%)", 0.1, 1.0, float(settings.risk_per_trade_pct), 0.1)
        daily = st.slider("حد ضرر روزانه (%)", 0.5, 5.0, float(settings.max_daily_loss_pct), 0.5)
        fee = st.number_input("کارمزد هر سمت (%)", 0.0, 1.0, float(settings.fee_pct), 0.01)
        slip = st.number_input("لغزش تخمینی (%)", 0.0, 1.0, float(settings.slippage_pct), 0.01)
        refresh = st.selectbox("تازه‌سازی (ثانیه)", [30, 60, 120, 300], index=[30, 60, 120, 300].index(settings.refresh_seconds))
        submitted = st.form_submit_button("ذخیره تنظیمات")
    if submitted:
        new = Settings(symbol, timeframe, settings.starting_balance, risk, daily, fee, slip, refresh, True).validate()
        write_json(CONFIG_PATH, asdict(new))
        st.success("ذخیره شد؛ صفحه را تازه‌سازی کن.")
    st.divider()
    if st.button("توقف / ادامه دستی", use_container_width=True):
        account.paused = not account.paused
        account.pause_reason = "Manual pause" if account.paused else ""
        write_json(STATE_PATH, account.to_dict())
        st.rerun()
    if st.button("بازنشانی حساب آزمایشی", use_container_width=True):
        account = PaperAccount(starting_balance=settings.starting_balance, cash=settings.starting_balance, day_start_equity=settings.starting_balance)
        write_json(STATE_PATH, account.to_dict())
        st.rerun()

# Always show the paper account, even when the external market-data service is down.
st.subheader("حساب آزمایشی")
a, b, c = st.columns(3)
a.metric("موجودی نقد", f"{account.cash:.2f} USDT")
b.metric("موجودی اولیه", f"{account.starting_balance:.2f} USDT")
c.metric("وضعیت حساب", "متوقف" if account.paused else "آماده بررسی")
if account.position:
    st.info(
        f"یک موقعیت آزمایشی باز وجود دارد (مقدار: {float(account.position.get('qty', 0)):.8f}). "
        "تا دریافت قیمت معتبر، ارزش لحظه‌ای و سود/زیان آن محاسبه نمی‌شود."
    )
else:
    st.caption("در حال حاضر موقعیت بازی وجود ندارد؛ موجودی نقد همان ارزش حساب آزمایشی است.")

st.caption("منبع داده: Binance Market Data Only (فقط داده عمومی؛ بدون API Key و بدون سفارش واقعی).")
st_autorefresh(interval=settings.refresh_seconds * 1000, key="mani_refresh")

try:
    raw_market = fetch_ohlcv(settings.symbol, settings.timeframe, 500)
    market = add_indicators(raw_market.iloc[:-1].copy()).reset_index(drop=True)
    if len(market) < 40:
        raise RuntimeError("داده کافی برای تحلیل دریافت نشد.")

    closed = market.iloc[-1]
    candle_id = closed["timestamp"].isoformat()
    day_key = datetime.now(timezone.utc).date().isoformat()
    message = process_closed_candle(account, market, settings, candle_id, day_key)
    write_json(STATE_PATH, account.to_dict())

    last_price = float(raw_market.iloc[-1]["close"])
    equity = account.equity(last_price, settings.fee_pct)
    open_pnl = 0.0
    if account.position:
        open_pnl = account.position["qty"] * last_price * (1 - settings.fee_pct / 100) - account.position["total_cost"]
    total_pnl = equity - account.starting_balance

    st.subheader("وضعیت بازار و ارزش حساب")
    a, b, c, d = st.columns(4)
    a.metric("ارزش حساب آزمایشی", f"{equity:.2f} USDT", f"{total_pnl:+.2f}")
    b.metric("نقد", f"{account.cash:.2f} USDT")
    c.metric("قیمت بازار", f"{last_price:,.4f} USDT")
    d.metric("سود/زیان باز", f"{open_pnl:+.2f} USDT")
    st.caption("ارزش حساب با کسر کارمزد فرضی خروج از موقعیت باز محاسبه می‌شود.")

    st.subheader("وضعیت موتور")
    st.info(("⏸ متوقف — " if account.paused else "🟢 فعال در حالت آزمایشی — ") + message)
    st.caption(f"آخرین کندل بسته‌شده: {candle_id} | زمان دریافت: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}")

    st.subheader("نمودار قیمت و EMA")
    st.line_chart(market.tail(150).set_index("timestamp")[["close", "ema_fast", "ema_slow"]])

    st.subheader("موقعیت باز")
    if account.position:
        st.dataframe(pd.DataFrame([account.position]), use_container_width=True, hide_index=True)
    else:
        st.write("موقعیت بازی وجود ندارد.")

    st.subheader("تاریخچه معاملات")
    if account.trades:
        trades = pd.DataFrame(account.trades)
        st.dataframe(trades.iloc[::-1], use_container_width=True, hide_index=True)
        sells = trades[trades["side"] == "SELL"]
        if not sells.empty:
            wins = int((sells["pnl"] > 0).sum())
            losses = int((sells["pnl"] <= 0).sum())
            x, y, z = st.columns(3)
            x.metric("بسته‌شده", len(sells))
            y.metric("برد / باخت", f"{wins} / {losses}")
            z.metric("سود/زیان بسته", f"{sells['pnl'].sum():+.4f} USDT")
    else:
        st.write("هنوز معامله‌ای ثبت نشده است.")
except Exception as exc:
    st.error("داده بازار دریافت نشد؛ موتور در این چرخه معامله جدیدی ثبت نکرده است. موجودی نقد و تنظیمات بالا همچنان نمایش داده می‌شوند.")
    st.code(str(exc))
