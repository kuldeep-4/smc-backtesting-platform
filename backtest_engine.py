"""
backtest_engine.py
--------------------
Takes raw trade signals (Entry/SL/TP) and simulates them forward
candle-by-candle to determine whether each trade hits its Take Profit
(WIN) or Stop Loss (LOSS) first.

Author: Kuldeep Singh Rajput
"""

import pandas as pd


def simulate_trade(data, trade, max_lookahead=200):
    """
    Walk forward from the entry candle and check each future candle:
      - Long trade:  if Low <= SL before High >= TP -> LOSS
                      if High >= TP before Low <= SL -> WIN
      - Short trade: mirrored (High >= SL is loss, Low <= TP is win)

    CONSERVATIVE ASSUMPTION: if a single candle's range touches BOTH
    the SL and TP, we assume SL was hit first. This is standard practice
    in backtesting because intra-candle order is unknown from OHLC data
    alone — assuming the worst case avoids overstating performance.

    INTERVIEW NOTE: this conservative SL-first rule is the single most
    important design decision in the whole backtest — it prevents the
    backtest from being overly optimistic.
    """
    entry_idx = trade['SignalIndex']
    entry = trade['Entry']
    sl = trade['StopLoss']
    tp = trade['TakeProfit']
    direction = trade['Direction']

    start = entry_idx + 1
    end = min(entry_idx + 1 + max_lookahead, len(data))

    for j in range(start, end):
        high = data['High'].iloc[j]
        low = data['Low'].iloc[j]

        if direction == 'Long':
            hit_sl = low <= sl
            hit_tp = high >= tp
        else:  # Short
            hit_sl = high >= sl
            hit_tp = low <= tp

        if hit_sl and hit_tp:
            # Both touched in the same candle -> assume SL first (conservative)
            return 'Loss', j
        elif hit_sl:
            return 'Loss', j
        elif hit_tp:
            return 'Win', j

    return 'Open', None  # trade never resolved within lookahead window


def calculate_r_multiple(trade, result):
    """
    R multiple = how many multiples of risk you made/lost.
    A win at 2R take-profit returns +2.0. A loss returns -1.0
    (you lost exactly your defined risk, by construction of the SL).
    """
    if result == 'Win':
        return trade['Risk'] and round(
            abs(trade['TakeProfit'] - trade['Entry']) / trade['Risk'], 2
        )
    elif result == 'Loss':
        return -1.0
    return None  # still open


def run_backtest(data, trades, max_lookahead=200):
    """
    Runs simulate_trade() over every signal and builds the full trade log.

    INTERVIEW NOTE: this is the function that turns "I found some
    patterns" into "I tested whether those patterns actually make money."
    That distinction is the whole point of a backtest.
    """
    trade_log = []

    for trade in trades:
        result, exit_idx = simulate_trade(data, trade, max_lookahead)

        if result == 'Open':
            continue  # skip unresolved trades (ran out of future data)

        r_multiple = calculate_r_multiple(trade, result)
        entry_idx = trade['SignalIndex']
        duration = exit_idx - entry_idx

        exit_price = trade['TakeProfit'] if result == 'Win' else trade['StopLoss']
        reward = abs(exit_price - trade['Entry'])

        trade_log.append({
            'Datetime': trade['Datetime'],
            'Setup': trade['Setup'],
            'Direction': trade['Direction'],
            'Entry': round(trade['Entry'], 2),
            'StopLoss': round(trade['StopLoss'], 2),
            'TakeProfit': round(trade['TakeProfit'], 2),
            'Risk': round(trade['Risk'], 2),
            'Reward': round(reward, 2),
            'RMultiple': r_multiple,
            'Result': result,
            'TradeDuration': duration,
            'EntryTime': trade['Datetime'],
            'ExitTime': data['Datetime'].iloc[exit_idx],
        })

    return pd.DataFrame(trade_log)


if __name__ == "__main__":
    from sample_data import generate_sample_data
    from core_detection import run_detection

    sample = generate_sample_data(n=800, seed=42)

    enriched, trades = run_detection(sample)
    print(f"Signals found: {len(trades)}")

    trade_log = run_backtest(enriched, trades)
    print(f"Resolved trades: {len(trade_log)}")
    print(trade_log)
