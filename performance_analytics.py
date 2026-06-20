"""
performance_analytics.py
---------------------------
Takes a completed trade log (from backtest_engine) and calculates
standard trading performance metrics.

Author: Kuldeep Singh Rajput
"""

import pandas as pd


def calculate_performance(trade_log):
    """
    INTERVIEW NOTE: these are standard metrics any trading-strategy
    evaluation uses — same family as evaluating an ML model (precision/
    recall) or a business funnel (conversion rate). The "language" is
    different but the thinking ("did this strategy actually perform
    well, and how confident can I be?") is the same analytical mindset.
    """
    if len(trade_log) == 0:
        return {}

    total_trades = len(trade_log)
    wins = trade_log[trade_log['Result'] == 'Win']
    losses = trade_log[trade_log['Result'] == 'Loss']

    win_count = len(wins)
    loss_count = len(losses)
    win_rate = (win_count / total_trades) * 100

    avg_r = trade_log['RMultiple'].mean()

    # Expectancy: average R you can expect to make PER TRADE, long run.
    # Formula: (win_rate * avg_win_R) - (loss_rate * avg_loss_R)
    avg_win_r = wins['RMultiple'].mean() if win_count > 0 else 0
    avg_loss_r = abs(losses['RMultiple'].mean()) if loss_count > 0 else 0
    win_rate_decimal = win_count / total_trades
    loss_rate_decimal = loss_count / total_trades
    expectancy = (win_rate_decimal * avg_win_r) - (loss_rate_decimal * avg_loss_r)

    # Profit Factor: gross R won / gross R lost. >1 means profitable system.
    gross_win_r = wins['RMultiple'].sum() if win_count > 0 else 0
    gross_loss_r = abs(losses['RMultiple'].sum()) if loss_count > 0 else 0
    profit_factor = (gross_win_r / gross_loss_r) if gross_loss_r > 0 else float('inf')

    # Max consecutive wins/losses -> tells you about psychological
    # drawdown risk, not just overall win rate
    max_consec_wins = _max_consecutive(trade_log['Result'], 'Win')
    max_consec_losses = _max_consecutive(trade_log['Result'], 'Loss')

    net_r = trade_log['RMultiple'].sum()

    return {
        'Total Trades': total_trades,
        'Winning Trades': win_count,
        'Losing Trades': loss_count,
        'Win Rate (%)': round(win_rate, 1),
        'Average R Multiple': round(avg_r, 2),
        'Expectancy (R/trade)': round(expectancy, 2),
        'Profit Factor': round(profit_factor, 2) if profit_factor != float('inf') else 'inf',
        'Average Win (R)': round(avg_win_r, 2),
        'Average Loss (R)': round(-avg_loss_r, 2),
        'Max Consecutive Wins': max_consec_wins,
        'Max Consecutive Losses': max_consec_losses,
        'Net R Generated': round(net_r, 2),
    }


def _max_consecutive(series, value):
    """Counts the longest streak of a given value in a sequence."""
    max_streak = 0
    current_streak = 0
    for v in series:
        if v == value:
            current_streak += 1
            max_streak = max(max_streak, current_streak)
        else:
            current_streak = 0
    return max_streak


def calculate_equity_curve(trade_log):
    """
    Builds a cumulative R-multiple equity curve over trade sequence.
    INTERVIEW NOTE: this is in R-multiples, not dollars, because R
    normalizes for risk — a strategy's equity curve in R tells you
    if the SYSTEM works, independent of how much capital you risk
    per trade.
    """
    if len(trade_log) == 0:
        return pd.DataFrame(columns=['TradeNumber', 'Datetime', 'RMultiple', 'CumulativeR'])

    sorted_log = trade_log.sort_values('EntryTime').reset_index(drop=True)
    sorted_log['CumulativeR'] = sorted_log['RMultiple'].cumsum()
    sorted_log['TradeNumber'] = range(1, len(sorted_log) + 1)
    return sorted_log[['TradeNumber', 'Datetime', 'RMultiple', 'CumulativeR']]


if __name__ == "__main__":
    from sample_data import generate_sample_data
    from core_detection import run_detection
    from backtest_engine import run_backtest

    sample = generate_sample_data(n=1500, seed=7)
    enriched, trades = run_detection(sample)
    trade_log = run_backtest(enriched, trades)

    print(f"Total resolved trades: {len(trade_log)}\n")

    perf = calculate_performance(trade_log)
    for k, v in perf.items():
        print(f"{k}: {v}")

    print("\nEquity Curve (last 5 rows):")
    equity = calculate_equity_curve(trade_log)
    print(equity.tail())
