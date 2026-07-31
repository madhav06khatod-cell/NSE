"""
NSE Candlestick Pattern Scanner — Streamlit version
Scans NSE stocks for Doji / Hammer / Engulfing family patterns across
5min, 15min, 75min, 1 Day and 1 Week timeframes, using free Yahoo Finance
data via yfinance (batched, server-side — no CORS proxy needed).

Run locally:
    pip install -r requirements.txt
    streamlit run app.py

Deploy free: push this folder to a GitHub repo and deploy on
https://share.streamlit.io (Streamlit Community Cloud).
"""

import time
import datetime as dt

import pandas as pd
import streamlit as st
import yfinance as yf

IST = "Asia/Kolkata"

# ----------------------------------------------------------------------
# Symbol universes (pulled from NSE's official index constituent files,
# late July 2026 — NSE reviews these semi-annually, so a few names may
# drift over time)
# ----------------------------------------------------------------------
NIFTY50 = [
    'ADANIENT', 'ADANIPORTS', 'APOLLOHOSP', 'ASIANPAINT', 'AXISBANK', 'BAJAJ-AUTO', 'BAJFINANCE',
    'BAJAJFINSV', 'BEL', 'BHARTIARTL', 'CIPLA', 'COALINDIA', 'DRREDDY', 'EICHERMOT', 'ETERNAL',
    'GRASIM', 'HCLTECH', 'HDFCBANK', 'HDFCLIFE', 'HINDALCO', 'HINDUNILVR', 'ICICIBANK', 'ITC',
    'INFY', 'INDIGO', 'JSWSTEEL', 'JIOFIN', 'KOTAKBANK', 'LT', 'M&M', 'MARUTI', 'MAXHEALTH',
    'NTPC', 'NESTLEIND', 'ONGC', 'POWERGRID', 'RELIANCE', 'SBILIFE', 'SHRIRAMFIN', 'SBIN',
    'SUNPHARMA', 'TCS', 'TATACONSUM', 'TMPV', 'TATASTEEL', 'TECHM', 'TITAN', 'TRENT', 'ULTRACEMCO',
    'WIPRO',
]

NIFTY100 = [
    'ABB', 'ADANIENSOL', 'ADANIENT', 'ADANIGREEN', 'ADANIPORTS', 'ADANIPOWER', 'AMBUJACEM',
    'APOLLOHOSP', 'ASIANPAINT', 'DMART', 'AXISBANK', 'BAJAJ-AUTO', 'BAJFINANCE', 'BAJAJFINSV',
    'BAJAJHLDNG', 'BANKBARODA', 'BEL', 'BPCL', 'BHARTIARTL', 'BOSCHLTD', 'BRITANNIA', 'CGPOWER',
    'CANBK', 'CHOLAFIN', 'CIPLA', 'COALINDIA', 'CUMMINSIND', 'DLF', 'DIVISLAB', 'DRREDDY',
    'EICHERMOT', 'ETERNAL', 'GAIL', 'GODREJCP', 'GRASIM', 'HCLTECH', 'HDFCAMC', 'HDFCBANK',
    'HDFCLIFE', 'HINDALCO', 'HAL', 'HINDUNILVR', 'HINDZINC', 'HYUNDAI', 'ICICIBANK', 'ITC',
    'INDHOTEL', 'IOC', 'IRFC', 'INFY', 'INDIGO', 'JSWSTEEL', 'JINDALSTEL', 'JIOFIN', 'KOTAKBANK',
    'LTM', 'LT', 'LODHA', 'M&M', 'MARUTI', 'MAXHEALTH', 'MAZDOCK', 'MUTHOOTFIN', 'NTPC',
    'NESTLEIND', 'ONGC', 'PIDILITIND', 'PFC', 'POWERGRID', 'PNB', 'RECLTD', 'RELIANCE', 'SBILIFE',
    'MOTHERSON', 'SHREECEM', 'SHRIRAMFIN', 'ENRIN', 'SIEMENS', 'SOLARINDS', 'SBIN', 'SUNPHARMA',
    'TVSMOTOR', 'TATACAP', 'TCS', 'TATACONSUM', 'TMCV', 'TMPV', 'TATAPOWER', 'TATASTEEL', 'TECHM',
    'TITAN', 'TORNTPHARM', 'TRENT', 'ULTRACEMCO', 'UNIONBANK', 'UNITDSPR', 'VBL', 'VEDL', 'WIPRO',
    'ZYDUSLIFE',
]

MIDCAP150 = [
    '360ONE', '3MINDIA', 'ACC', 'AIAENG', 'APLAPOLLO', 'AUBANK', 'AWL', 'ABBOTINDIA', 'ATGL',
    'ABCAPITAL', 'AJANTPHARM', 'ALKEM', 'ANTHEM', 'APARINDS', 'APOLLOTYRE', 'ASHOKLEY', 'ASTRAL',
    'AUROPHARMA', 'AIIL', 'BSE', 'BAJAJHFL', 'BALKRISIND', 'BANKINDIA', 'MAHABANK', 'BERGEPAINT',
    'BDL', 'BHARATFORG', 'BHEL', 'BHARTIHEXA', 'GROWW', 'BIOCON', 'BLUESTARCO', 'CRISIL',
    'COCHINSHIP', 'COFORGE', 'COLPAL', 'CONCOR', 'COROMANDEL', 'DABUR', 'DALBHARAT', 'DIXON',
    'ENDURANCE', 'ESCORTS', 'EXIDEIND', 'NYKAA', 'FEDERALBNK', 'FORTIS', 'GVT&D', 'GMRAIRPORT',
    'GICRE', 'GLAXO', 'GLENMARK', 'MEDANTA', 'GODFRYPHLP', 'GODREJIND', 'GODREJPROP', 'FLUOROCHEM',
    'HDBFS', 'HAVELLS', 'HEROMOTOCO', 'HEXT', 'HINDPETRO', 'POWERINDIA', 'HONAUT', 'HUDCO',
    'ICICIGI', 'ICICIAMC', 'ICICIPRULI', 'IDFCFIRSTB', 'ITCHOTELS', 'INDIANB', 'IRCTC', 'IREDA',
    'INDUSTOWER', 'INDUSINDBK', 'NAUKRI', 'IPCALAB', 'JKCEMENT', 'JSWENERGY', 'JSWINFRA', 'JSL',
    'JUBLFOOD', 'KPRMILL', 'KEI', 'KPITTECH', 'KALYANKJIL', 'LTF', 'LTTS', 'LGEINDIA', 'LICHSGFIN',
    'LAURUSLABS', 'LENSKART', 'LICI', 'LINDEINDIA', 'LLOYDSME', 'LUPIN', 'MRF', 'M&MFIN',
    'MANKIND', 'MARICO', 'MFSL', 'MOTILALOFS', 'MPHASIS', 'MCX', 'NHPC', 'NLCINDIA', 'NMDC',
    'NTPCGREEN', 'NATIONALUM', 'NAM-INDIA', 'OBEROIRLTY', 'OIL', 'PAYTM', 'OFSS', 'POLICYBZR',
    'PIIND', 'PAGEIND', 'PATANJALI', 'PERSISTENT', 'PETRONET', 'PHOENIXLTD', 'POLYCAB',
    'PREMIERENE', 'PRESTIGE', 'RADICO', 'RVNL', 'SBICARD', 'SJVN', 'SRF', 'SCHAEFFLER', 'SAIL',
    'SUNDARMFIN', 'SUPREMEIND', 'SUZLON', 'SWIGGY', 'TATACOMM', 'TATAELXSI', 'TATAINVEST', 'NIACL',
    'THERMAX', 'TORNTPOWER', 'TIINDIA', 'UNOMINDA', 'UPL', 'UBL', 'VMM', 'IDEA', 'VOLTAS',
    'WAAREEENER', 'YESBANK',
]

# "Nifty 250" == Nifty LargeMidcap 250 == Nifty 100 + Nifty Midcap 150
NIFTY250 = NIFTY100 + MIDCAP150

UNIVERSES = {
    "Nifty 10 (quick test)": NIFTY50[:10],
    "Nifty 50": NIFTY50,
    "Nifty 100": NIFTY100,
    "Nifty 250 (LargeMidcap)": NIFTY250,
    "Custom": [],
}

# ----------------------------------------------------------------------
# Timeframe configuration
# ----------------------------------------------------------------------
TF_CONFIG = {
    "5 min":   dict(interval="5m",  period="5d",  aggregate=None),
    "15 min":  dict(interval="15m", period="1mo", aggregate=None),
    "75 min":  dict(interval="15m", period="1mo", aggregate=5),
    "1 Day":   dict(interval="1d",  period="6mo", aggregate=None),
    "1 Week":  dict(interval="1wk", period="2y",  aggregate=None),
}

PATTERN_LABEL = {
    "doji_std": "Doji", "doji_dragonfly": "Dragonfly Doji", "doji_gravestone": "Gravestone Doji",
    "doji_longlegged": "Long-Legged Doji", "hammer": "Hammer", "inv_hammer": "Inverted Hammer",
    "hanging_man": "Hanging Man", "shooting_star": "Shooting Star",
    "bull_engulf": "Bullish Engulfing", "bear_engulf": "Bearish Engulfing",
}
PATTERN_DIR = {
    "doji_std": "Neutral", "doji_dragonfly": "Bullish", "doji_gravestone": "Bearish",
    "doji_longlegged": "Neutral", "hammer": "Bullish", "inv_hammer": "Bullish",
    "hanging_man": "Bearish", "shooting_star": "Bearish",
    "bull_engulf": "Bullish", "bear_engulf": "Bearish",
}
DIR_MARK = {"Bullish": "▲ Bullish", "Bearish": "▼ Bearish", "Neutral": "● Neutral"}

# ----------------------------------------------------------------------
# Data fetching (batched, cached)
# ----------------------------------------------------------------------
@st.cache_data(ttl=60, show_spinner=False)
def fetch_bulk(tickers: tuple, interval: str, period: str) -> pd.DataFrame:
    """One batched call for a whole chunk of tickers — this is the main
    speed advantage over fetching symbols one at a time."""
    return yf.download(
        tickers=list(tickers),
        period=period,
        interval=interval,
        group_by="ticker",
        threads=True,
        progress=False,
        auto_adjust=False,
    )


def extract_symbol_df(bulk: pd.DataFrame, ticker: str):
    try:
        sub = bulk[ticker] if isinstance(bulk.columns, pd.MultiIndex) else bulk
        sub = sub.rename(columns=str.lower)[["open", "high", "low", "close"]].dropna()
        if sub.empty:
            return None
        if sub.index.tz is None:
            sub.index = sub.index.tz_localize(IST)
        else:
            sub.index = sub.index.tz_convert(IST)
        return sub
    except Exception:
        return None


def aggregate_75(df: pd.DataFrame) -> pd.DataFrame:
    """Combine five consecutive 15-min candles per session into one 75-min
    candle (9:15-15:30 IST = five 75-min blocks). Not a native interval."""
    if df is None or df.empty:
        return df
    out = []
    for _, grp in df.groupby(df.index.date):
        grp = grp.sort_index()
        for i in range(0, len(grp), 5):
            chunk = grp.iloc[i:i + 5]
            if chunk.empty:
                continue
            out.append({
                "t": chunk.index[0],
                "open": chunk.iloc[0]["open"],
                "high": chunk["high"].max(),
                "low": chunk["low"].min(),
                "close": chunk.iloc[-1]["close"],
            })
    if not out:
        return pd.DataFrame(columns=["open", "high", "low", "close"])
    return pd.DataFrame(out).set_index("t")


# ----------------------------------------------------------------------
# Pattern detection (same rules as the HTML version, ported to Python)
# ----------------------------------------------------------------------
def detect_patterns(c, prev, prev_avg_close):
    matches = []
    r = c["high"] - c["low"]
    if r <= 0:
        return matches
    b = abs(c["close"] - c["open"])
    uw = c["high"] - max(c["open"], c["close"])
    lw = min(c["open"], c["close"]) - c["low"]
    body_ratio = b / r

    # Doji family
    if body_ratio <= 0.1:
        if lw >= 0.6 * r and uw <= 0.1 * r:
            matches.append("doji_dragonfly")
        elif uw >= 0.6 * r and lw <= 0.1 * r:
            matches.append("doji_gravestone")
        elif uw >= 0.35 * r and lw >= 0.35 * r:
            matches.append("doji_longlegged")
        else:
            matches.append("doji_std")

    # Hammer family (needs simple trend context)
    downtrend = prev_avg_close is not None and c["close"] < prev_avg_close
    uptrend = prev_avg_close is not None and c["close"] > prev_avg_close
    if 0 < body_ratio <= 0.35:
        long_lower, tiny_upper = lw >= 2 * b, uw <= 0.15 * r
        long_upper, tiny_lower = uw >= 2 * b, lw <= 0.15 * r
        if long_lower and tiny_upper:
            if downtrend:
                matches.append("hammer")
            elif uptrend:
                matches.append("hanging_man")
        if long_upper and tiny_lower:
            if downtrend:
                matches.append("inv_hammer")
            elif uptrend:
                matches.append("shooting_star")

    # Engulfing family
    if prev is not None:
        prev_red, prev_green = prev["close"] < prev["open"], prev["close"] > prev["open"]
        curr_green = c["close"] > c["open"]
        if prev_red and curr_green and c["open"] <= prev["close"] and c["close"] >= prev["open"]:
            matches.append("bull_engulf")
        if prev_green and not curr_green and c["open"] >= prev["close"] and c["close"] <= prev["open"]:
            matches.append("bear_engulf")

    return matches


def scan_symbol(symbol, df, selected_patterns):
    if df is None or len(df) < 2:
        return []
    last, prev = df.iloc[-1], df.iloc[-2]
    lookback = df.iloc[max(0, len(df) - 4):len(df) - 1]
    prev_avg_close = lookback["close"].mean() if len(lookback) else None
    matched = detect_patterns(last, prev, prev_avg_close)
    rows = []
    for p in matched:
        if p in selected_patterns:
            rows.append({
                "Symbol": symbol, "Pattern": PATTERN_LABEL[p], "Direction": DIR_MARK[PATTERN_DIR[p]],
                "Candle time (IST)": df.index[-1].strftime("%d/%m %H:%M"),
                "Open": round(last["open"], 2), "High": round(last["high"], 2),
                "Low": round(last["low"], 2), "Close": round(last["close"], 2),
            })
    return rows


# ----------------------------------------------------------------------
# Scan runner — chunked so we get a progress bar without losing the
# speed benefit of batched downloads
# ----------------------------------------------------------------------
def run_scan(symbols, interval, period, aggregate, selected_patterns, progress_bar, status_text):
    all_rows, failed = [], []
    chunk_size = 20
    chunks = [symbols[i:i + chunk_size] for i in range(0, len(symbols), chunk_size)]
    done = 0
    for chunk in chunks:
        tickers = tuple(s + ".NS" for s in chunk)
        try:
            bulk = fetch_bulk(tickers, interval, period)
        except Exception:
            bulk = None
        for s in chunk:
            tk = s + ".NS"
            df = extract_symbol_df(bulk, tk) if bulk is not None else None
            if df is None or df.empty:
                failed.append(s)
                continue
            if aggregate:
                df = aggregate_75(df)
            all_rows.extend(scan_symbol(s, df, selected_patterns))
        done += len(chunk)
        progress_bar.progress(done / len(symbols))
        status_text.text(f"{done} / {len(symbols)} symbols scanned")
    return all_rows, failed


# ----------------------------------------------------------------------
# UI
# ----------------------------------------------------------------------
st.set_page_config(page_title="NSE Candlestick Scanner", layout="wide")
st.title("NSE Candlestick Pattern Scanner")
st.caption("Doji · Hammer · Engulfing — across 5m / 15m / 75m / 1D / 1W · free Yahoo Finance data via yfinance")

with st.sidebar:
    st.header("Timeframe")
    tf_label = st.radio("Timeframe", list(TF_CONFIG.keys()), index=0, label_visibility="collapsed")

    st.header("Patterns")
    pattern_keys = list(PATTERN_LABEL.keys())
    selected = st.multiselect(
        "Patterns to scan for", pattern_keys,
        default=pattern_keys, format_func=lambda k: PATTERN_LABEL[k],
        label_visibility="collapsed",
    )

    st.header("Stocks")
    universe_choice = st.selectbox("Universe", list(UNIVERSES.keys()), index=0)
    if universe_choice == "Custom":
        custom_text = st.text_area("Symbols (comma or newline separated, no .NS needed)", height=100)
        symbols = [s.strip().upper() for s in custom_text.replace("\n", ",").split(",") if s.strip()]
    else:
        symbols = UNIVERSES[universe_choice]
        st.caption(f"{len(symbols)} symbols loaded")

    run = st.button("Run Scan", type="primary", use_container_width=True)

if run:
    if not symbols:
        st.warning("Add at least one symbol.")
    elif not selected:
        st.warning("Select at least one pattern.")
    else:
        cfg = TF_CONFIG[tf_label]
        progress_bar = st.progress(0.0)
        status_text = st.empty()
        t0 = time.time()
        rows, failed = run_scan(
            symbols, cfg["interval"], cfg["period"], cfg["aggregate"],
            set(selected), progress_bar, status_text,
        )
        status_text.text(f"Done in {time.time() - t0:.1f}s")

        if rows:
            df_out = pd.DataFrame(rows)
            st.subheader(f"{len(df_out)} match(es)")

            st.dataframe(df_out, use_container_width=True, hide_index=True)
        else:
            st.info("No matches — no selected pattern was found on the latest candle for these symbols on this timeframe.")

        if failed:
            with st.expander(f"{len(failed)} symbol(s) failed to load"):
                st.write(", ".join(failed))

st.markdown("---")
st.caption(
    "Data: free Yahoo Finance via yfinance — batched per-chunk requests, cached for 60s, "
    "no guarantee of uptime, accuracy, or true real-time pricing. "
    "75-min candles are five combined 15-min candles per session (9:15-15:30 IST). "
    "This tool detects candlestick shapes only — not investment advice."
)
