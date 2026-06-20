"""
dashboard.py
--------------
Professional Streamlit dashboard for the SMC backtesting platform.
Wraps: detection -> backtest -> analytics -> chart -> trade log.

Author: Kuldeep Singh Rajput

Run with:
    streamlit run dashboard.py
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from sample_data import generate_sample_data
from core_detection import run_detection
from backtest_engine import run_backtest
from performance_analytics import calculate_performance, calculate_equity_curve
from chart_builder import build_candlestick_chart

st.set_page_config(page_title="SMC Backtesting Platform", layout="wide")

st.title("📈 Smart Money Concepts — Backtesting Platform")
st.caption(
    "Detects Liquidity Sweep & Break+Retest setups, simulates each trade "
    "forward with defined Entry/SL/TP, and reports full strategy performance."
)

# ============================================================
# SIDEBAR — data + strategy settings
# ============================================================
with st.sidebar:
    st.header("Data")
    uploaded_file = st.file_uploader(
        "Upload OHLC CSV", type=["csv"],
        help="Needs columns: Datetime, Open, High, Low, Close"
    )
    st.caption("No file? Sample BTC-style data is used below.")

    st.divider()
    st.header("Strategy Settings")
    lookback = st.slider("Swing lookback (candles each side)", 2, 6, 3)
    risk_reward = st.slider("Risk:Reward (Take Profit multiple)", 1.0, 4.0, 2.0, step=0.5)
    retest_window = st.slider("Retest search window (candles)", 5, 30, 15)

    st.divider()
    st.caption("Built by Kuldeep Singh Rajput")

# ============================================================
# LOAD DATA
# ============================================================
if uploaded_file is not None:
    raw = pd.read_csv(uploaded_file)
    col_map = {c.lower(): c for c in raw.columns}
    required = ['datetime', 'open', 'high', 'low', 'close']
    missing = [r for r in required if r not in col_map]

    if missing:
        st.error(f"CSV is missing required columns: {missing}. "
                 f"Expected (case-insensitive): Datetime, Open, High, Low, Close")
        st.stop()

    data = raw.rename(columns={col_map[r]: r.capitalize() for r in required})
    data['Datetime'] = pd.to_datetime(data['Datetime'])
    data = data[['Datetime', 'Open', 'High', 'Low', 'Close']].dropna().reset_index(drop=True)
    st.sidebar.success(f"Loaded {len(data)} candles from your CSV")
else:
    data = generate_sample_data(n=1200, seed=7)
    st.sidebar.info("Using generated sample data")

# ============================================================
# RUN PIPELINE
# ============================================================
with st.spinner("Running detection + backtest..."):
    enriched, raw_trades = run_detection(
        data, lookback=lookback, risk_reward=risk_reward, retest_window=retest_window
    )
    trade_log = run_backtest(enriched, raw_trades)
    perf = calculate_performance(trade_log)
    equity = calculate_equity_curve(trade_log)

if len(trade_log) == 0:
    st.warning(
        "No trades resolved with the current data/settings. Try uploading more "
        "candles, or loosen the sidebar settings (lower R:R, wider retest window)."
    )
    st.stop()

# ============================================================
# SECTION 1: Candlestick chart
# ============================================================
st.subheader("1. Candlestick Chart — Market Structure & Trades")
fig = build_candlestick_chart(enriched, trade_log)
st.plotly_chart(fig, use_container_width=True)

# ============================================================
# SECTION 2: Setup statistics
# ============================================================
st.subheader("2. Setup Statistics")

setup_counts = trade_log['Setup'].value_counts()
setup_winrates = trade_log.groupby('Setup')['Result'].apply(
    lambda x: (x == 'Win').mean() * 100
)

cols = st.columns(len(setup_counts))
for col, setup_name in zip(cols, setup_counts.index):
    col.metric(
        setup_name,
        f"{setup_winrates[setup_name]:.0f}% win rate",
        f"{setup_counts[setup_name]} trades"
    )

# ============================================================
# SECTION 3: Performance metrics
# ============================================================
st.subheader("3. Performance Metrics")

m1, m2, m3, m4 = st.columns(4)
m1.metric("Total Trades", perf['Total Trades'])
m2.metric("Win Rate", f"{perf['Win Rate (%)']}%")
m3.metric("Expectancy (R/trade)", perf['Expectancy (R/trade)'])
m4.metric("Profit Factor", perf['Profit Factor'])

m5, m6, m7, m8 = st.columns(4)
m5.metric("Net R Generated", perf['Net R Generated'])
m6.metric("Avg Win (R)", perf['Average Win (R)'])
m7.metric("Avg Loss (R)", perf['Average Loss (R)'])
m8.metric("Max Consec. Wins / Losses",
          f"{perf['Max Consecutive Wins']} / {perf['Max Consecutive Losses']}")

# ============================================================
# SECTION 4: Equity curve
# ============================================================
st.subheader("4. Equity Curve (Cumulative R)")

eq_fig = go.Figure()
eq_fig.add_trace(go.Scatter(
    x=equity['TradeNumber'], y=equity['CumulativeR'],
    mode='lines+markers', name='Cumulative R',
    line=dict(color='#1565c0', width=2)
))
eq_fig.add_hline(y=0, line_dash='dash', line_color='gray')
eq_fig.update_layout(
    height=350, xaxis_title='Trade Number', yaxis_title='Cumulative R',
    hovermode='x unified'
)
st.plotly_chart(eq_fig, use_container_width=True)

# ============================================================
# SECTION 5: Trade log table
# ============================================================
st.subheader("5. Trade Log")

display_log = trade_log.copy()
display_log['Result'] = display_log['Result'].map({'Win': '✅ Win', 'Loss': '❌ Loss'})
st.dataframe(
    display_log[['Datetime', 'Setup', 'Direction', 'Entry', 'StopLoss', 'TakeProfit',
                 'Risk', 'Reward', 'RMultiple', 'Result', 'TradeDuration', 'ExitTime']],
    use_container_width=True, hide_index=True
)

# ============================================================
# SECTION 6: Download
# ============================================================
st.subheader("6. Download Trade Log")
csv_export = trade_log.to_csv(index=False).encode('utf-8')
st.download_button("📥 Download Trade Log CSV", csv_export, "trade_log.csv", "text/csv")

st.divider()
with st.expander("ℹ️ About this platform / methodology"):
    st.markdown("""
    **Two setups tested:**
    - **Liquidity Sweep** (reversal): wick breaks a swing level, close stays inside,
      then a strong confirmation candle (body > 50% of range) triggers entry.
    - **Break + Retest** (continuation): price closes beyond a swing level (BOS),
      retests that level, then a strong rejection candle triggers entry.

    **Risk management:** every trade uses a fixed Risk:Reward ratio (set in the
    sidebar). Stop Loss is placed at the sweep/retest extreme; Take Profit is a
    multiple of the resulting risk.

    **Backtest rule:** each trade is simulated forward candle-by-candle. If a single
    candle's range touches both SL and TP, **SL is assumed to hit first** — a
    conservative rule, since exact intra-candle order isn't knowable from OHLC data.

    Built by Kuldeep Singh Rajput as a way to statistically validate discretionary
    Smart Money Concepts trading setups using Python.
    """)
