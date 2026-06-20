"""
chart_builder.py
-------------------
Builds an interactive Plotly candlestick chart showing the full
market-structure story: swings, sweeps, BOS, retests, and every
trade's entry/SL/TP levels.

Author: Kuldeep Singh Rajput
"""

import plotly.graph_objects as go


def build_candlestick_chart(data, trades_df=None, trade_signals=None):
    """
    data: enriched OHLC dataframe (from core_detection.run_detection)
    trades_df: resolved trade log (from backtest_engine.run_backtest) - optional
    trade_signals: raw signal list (from core_detection) - optional, used
                   for marking entry/SL/TP if trades_df not yet computed

    INTERVIEW NOTE: candlesticks are a richer visualization than a line
    chart because wicks matter directly to our strategy logic (a sweep
    IS a wick event) — a line chart (close-only) would hide exactly the
    pattern we're detecting.
    """
    fig = go.Figure()

    # --- Candlesticks ---
    fig.add_trace(go.Candlestick(
        x=data['Datetime'],
        open=data['Open'], high=data['High'],
        low=data['Low'], close=data['Close'],
        name='Price',
        increasing_line_color='#26a69a', decreasing_line_color='#ef5350'
    ))

    # --- Swing highs / lows ---
    sh = data[data['SwingHigh']]
    sl = data[data['SwingLow']]
    fig.add_trace(go.Scatter(
        x=sh['Datetime'], y=sh['High'] * 1.0015, mode='markers',
        name='Swing High', marker=dict(color='lightgray', size=6, symbol='triangle-down')
    ))
    fig.add_trace(go.Scatter(
        x=sl['Datetime'], y=sl['Low'] * 0.9985, mode='markers',
        name='Swing Low', marker=dict(color='lightgray', size=6, symbol='triangle-up')
    ))

    # --- BOS events ---
    bos_bull = data[data['BOS_Bullish']]
    bos_bear = data[data['BOS_Bearish']]
    fig.add_trace(go.Scatter(
        x=bos_bull['Datetime'], y=bos_bull['Close'], mode='markers',
        name='BOS (Bullish)', marker=dict(color='#1565c0', size=10, symbol='triangle-up'),
        legendgroup='bos'
    ))
    fig.add_trace(go.Scatter(
        x=bos_bear['Datetime'], y=bos_bear['Close'], mode='markers',
        name='BOS (Bearish)', marker=dict(color='#1565c0', size=10, symbol='triangle-down'),
        legendgroup='bos'
    ))

    # --- Trade entries, SL, TP (if we have resolved trades) ---
    if trades_df is not None and len(trades_df) > 0:
        wins = trades_df[trades_df['Result'] == 'Win']
        losses = trades_df[trades_df['Result'] == 'Loss']

        fig.add_trace(go.Scatter(
            x=wins['EntryTime'], y=wins['Entry'], mode='markers',
            name='Entry (Win)', marker=dict(color='#2e7d32', size=11, symbol='circle',
                                             line=dict(color='black', width=1))
        ))
        fig.add_trace(go.Scatter(
            x=losses['EntryTime'], y=losses['Entry'], mode='markers',
            name='Entry (Loss)', marker=dict(color='#c62828', size=11, symbol='circle',
                                              line=dict(color='black', width=1))
        ))

        # SL / TP as small markers at entry time (full levels would clutter
        # the chart with hundreds of lines, so we mark the values instead)
        fig.add_trace(go.Scatter(
            x=trades_df['EntryTime'], y=trades_df['StopLoss'], mode='markers',
            name='Stop Loss', marker=dict(color='#d32f2f', size=6, symbol='x'),
            opacity=0.6
        ))
        fig.add_trace(go.Scatter(
            x=trades_df['EntryTime'], y=trades_df['TakeProfit'], mode='markers',
            name='Take Profit', marker=dict(color='#388e3c', size=6, symbol='x'),
            opacity=0.6
        ))

    fig.update_layout(
        height=600,
        xaxis_title='Date', yaxis_title='Price',
        xaxis_rangeslider_visible=False,
        hovermode='x unified',
        legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='left', x=0)
    )

    return fig


if __name__ == "__main__":
    from sample_data import generate_sample_data
    from core_detection import run_detection
    from backtest_engine import run_backtest

    sample = generate_sample_data(n=500, seed=42)
    enriched, trades = run_detection(sample)
    trade_log = run_backtest(enriched, trades)

    fig = build_candlestick_chart(enriched, trade_log)
    fig.write_html("test_chart.html")
    print("Chart saved to test_chart.html — open it in a browser to inspect.")
    print(f"Plotted {len(trade_log)} resolved trades on {len(enriched)} candles.")
