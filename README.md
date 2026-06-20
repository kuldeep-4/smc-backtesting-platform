# SMC Backtesting Platform — Setup

## Files
- `sample_data.py` — generates realistic sample BTC data (used if no CSV uploaded)
- `core_detection.py` — swing/sweep/BOS/retest detection + builds raw trade signals (Entry/SL/TP)
- `backtest_engine.py` — simulates each trade forward to determine Win/Loss
- `performance_analytics.py` — win rate, expectancy, profit factor, equity curve
- `chart_builder.py` — interactive Plotly candlestick chart
- `dashboard.py` — the Streamlit app that ties everything together

**All 6 files must be in the SAME folder** — they import from each other.

## Run it

```bash
pip install streamlit plotly pandas numpy
streamlit run dashboard.py
```

It'll open in your browser automatically (usually `http://localhost:8501`).

## CSV format (if you upload your own data)
Columns needed (case-insensitive): `Datetime, Open, High, Low, Close`

## Quick test of just the logic (no UI)
You can run any file directly to smoke-test it on its own:
```bash
python core_detection.py
python backtest_engine.py
python performance_analytics.py
python chart_builder.py
```
Each prints results to the terminal so you can sanity-check before opening the dashboard.
