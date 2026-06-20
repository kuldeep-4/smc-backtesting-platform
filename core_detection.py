"""
core_detection.py
-------------------
Detects market structure (swings, sweeps, BOS) and generates
full trade signals (Entry, Stop Loss, Take Profit) for two setups:

  1. Liquidity Sweep Reversal
  2. Break + Retest Continuation

Author: Kuldeep Singh Rajput
"""

import pandas as pd

LOOKBACK = 3
RETEST_TOLERANCE = 0.0015
RETEST_WINDOW = 15
RISK_REWARD = 2.0  # 2R take profit


# ============================================================
# 1. SWING HIGH / SWING LOW DETECTION
# ============================================================
def detect_swings(data, lookback=LOOKBACK):
    """
    A swing high/low is a candle whose High/Low is the most extreme
    point within `lookback` candles on each side.
    INTERVIEW NOTE: same logic as before — nothing new here.
    """
    swing_high = [False] * len(data)
    swing_low = [False] * len(data)
    for i in range(lookback, len(data) - lookback):
        window_highs = data['High'].iloc[i - lookback: i + lookback + 1]
        window_lows = data['Low'].iloc[i - lookback: i + lookback + 1]
        if data['High'].iloc[i] == window_highs.max():
            swing_high[i] = True
        if data['Low'].iloc[i] == window_lows.min():
            swing_low[i] = True
    return swing_high, swing_low


# ============================================================
# 2. CANDLE HELPER — body strength check
# ============================================================
def is_strong_bullish(open_, high, low, close, min_body_pct=0.5):
    """
    A 'confirmation' candle: closes bullish AND its real body is more
    than 50% of its total wick-to-wick range. This filters out weak,
    indecisive candles (like dojis) from confirming a trade signal.

    INTERVIEW NOTE: if asked "why body % and not just bullish close" —
    answer: a bullish candle with a tiny body and huge wicks shows
    indecision, not real momentum. Body % filters for conviction.
    """
    total_range = high - low
    if total_range == 0:
        return False
    body = close - open_
    return close > open_ and (body / total_range) > min_body_pct


def is_strong_bearish(open_, high, low, close, min_body_pct=0.5):
    total_range = high - low
    if total_range == 0:
        return False
    body = open_ - close
    return close < open_ and (body / total_range) > min_body_pct


# ============================================================
# 3. LIQUIDITY SWEEP REVERSAL SETUP -> generates trade signals
# ============================================================
def detect_liquidity_sweep_trades(data, risk_reward=RISK_REWARD):
    """
    Bullish: sweep of swing low (wick below, close above) -> wait for
    a strong bullish confirmation candle -> enter long.
    Bearish: mirror logic on swing highs.

    Returns a list of trade signal dicts (not yet backtested).

    INTERVIEW NOTE: this function only FINDS signals. It does NOT
    check whether they win or lose — that's the backtest engine's job
    (separation of concerns: detection vs evaluation).
    """
    trades = []

    last_swing_high, last_swing_high_swept = None, True
    last_swing_low, last_swing_low_swept = None, True

    for i in range(len(data)):
        if data['SwingHigh'].iloc[i]:
            last_swing_high, last_swing_high_swept = data['High'].iloc[i], False
        if data['SwingLow'].iloc[i]:
            last_swing_low, last_swing_low_swept = data['Low'].iloc[i], False

        high, low, close = data['High'].iloc[i], data['Low'].iloc[i], data['Close'].iloc[i]

        # --- Bullish sweep (of a swing low) ---
        if last_swing_low is not None and not last_swing_low_swept:
            if low < last_swing_low and close > last_swing_low:
                last_swing_low_swept = True
                sweep_low_price = low  # this becomes the Stop Loss

                # Look forward for a strong bullish confirmation candle
                for j in range(i + 1, min(i + 6, len(data))):
                    o, h, l, c = (data['Open'].iloc[j], data['High'].iloc[j],
                                  data['Low'].iloc[j], data['Close'].iloc[j])
                    if is_strong_bullish(o, h, l, c):
                        entry = c
                        sl = sweep_low_price
                        risk = entry - sl
                        if risk <= 0:
                            break  # invalid setup, skip
                        tp = entry + (risk_reward * risk)
                        trades.append({
                            'Datetime': data['Datetime'].iloc[j],
                            'SignalIndex': j,
                            'Setup': 'Liquidity Sweep',
                            'Direction': 'Long',
                            'Entry': entry, 'StopLoss': sl, 'TakeProfit': tp,
                            'Risk': risk, 'SweepIndex': i
                        })
                        break

        # --- Bearish sweep (of a swing high) ---
        if last_swing_high is not None and not last_swing_high_swept:
            if high > last_swing_high and close < last_swing_high:
                last_swing_high_swept = True
                sweep_high_price = high  # this becomes the Stop Loss

                for j in range(i + 1, min(i + 6, len(data))):
                    o, h, l, c = (data['Open'].iloc[j], data['High'].iloc[j],
                                  data['Low'].iloc[j], data['Close'].iloc[j])
                    if is_strong_bearish(o, h, l, c):
                        entry = c
                        sl = sweep_high_price
                        risk = sl - entry
                        if risk <= 0:
                            break
                        tp = entry - (risk_reward * risk)
                        trades.append({
                            'Datetime': data['Datetime'].iloc[j],
                            'SignalIndex': j,
                            'Setup': 'Liquidity Sweep',
                            'Direction': 'Short',
                            'Entry': entry, 'StopLoss': sl, 'TakeProfit': tp,
                            'Risk': risk, 'SweepIndex': i
                        })
                        break

    return trades


# ============================================================
# 4. BREAK + RETEST CONTINUATION SETUP -> generates trade signals
# ============================================================
def detect_bos(data):
    """Detects Break of Structure (close beyond last unbroken swing)."""
    bos_bullish = [False] * len(data)
    bos_bearish = [False] * len(data)
    bos_level = [None] * len(data)

    last_swing_high, last_swing_high_broken = None, True
    last_swing_low, last_swing_low_broken = None, True

    for i in range(len(data)):
        if data['SwingHigh'].iloc[i]:
            last_swing_high, last_swing_high_broken = data['High'].iloc[i], False
        if data['SwingLow'].iloc[i]:
            last_swing_low, last_swing_low_broken = data['Low'].iloc[i], False

        close = data['Close'].iloc[i]

        if last_swing_high is not None and not last_swing_high_broken:
            if close > last_swing_high:
                bos_bullish[i] = True
                bos_level[i] = last_swing_high
                last_swing_high_broken = True

        if last_swing_low is not None and not last_swing_low_broken:
            if close < last_swing_low:
                bos_bearish[i] = True
                bos_level[i] = last_swing_low
                last_swing_low_broken = True

    return bos_bullish, bos_bearish, bos_level


def detect_break_retest_trades(data, risk_reward=RISK_REWARD,
                                retest_window=RETEST_WINDOW, tolerance=RETEST_TOLERANCE):
    """
    After a BOS, wait for price to come back and retest the broken level,
    then wait for a strong rejection candle in the BOS direction -> enter.

    INTERVIEW NOTE: "retest low/high" as Stop Loss makes sense because
    if price breaks past the retest candle's extreme, the continuation
    idea is invalidated.
    """
    trades = []

    for i in range(len(data)):
        is_bullish = data['BOS_Bullish'].iloc[i]
        is_bearish = data['BOS_Bearish'].iloc[i]
        if not (is_bullish or is_bearish):
            continue

        level = data['BOS_Level'].iloc[i]
        retest_idx = None

        for j in range(i + 1, min(i + 1 + retest_window, len(data))):
            low_j, high_j = data['Low'].iloc[j], data['High'].iloc[j]
            if abs(low_j - level) / level <= tolerance or abs(high_j - level) / level <= tolerance:
                retest_idx = j
                break

        if retest_idx is None:
            continue

        # Look forward from the retest candle for a strong rejection candle
        for j in range(retest_idx, min(retest_idx + 6, len(data))):
            o, h, l, c = (data['Open'].iloc[j], data['High'].iloc[j],
                          data['Low'].iloc[j], data['Close'].iloc[j])

            if is_bullish and is_strong_bullish(o, h, l, c):
                entry = c
                sl = data['Low'].iloc[retest_idx]
                risk = entry - sl
                if risk <= 0:
                    break
                tp = entry + (risk_reward * risk)
                trades.append({
                    'Datetime': data['Datetime'].iloc[j],
                    'SignalIndex': j,
                    'Setup': 'Break + Retest',
                    'Direction': 'Long',
                    'Entry': entry, 'StopLoss': sl, 'TakeProfit': tp,
                    'Risk': risk, 'BOSIndex': i, 'RetestIndex': retest_idx
                })
                break

            if is_bearish and is_strong_bearish(o, h, l, c):
                entry = c
                sl = data['High'].iloc[retest_idx]
                risk = sl - entry
                if risk <= 0:
                    break
                tp = entry - (risk_reward * risk)
                trades.append({
                    'Datetime': data['Datetime'].iloc[j],
                    'SignalIndex': j,
                    'Setup': 'Break + Retest',
                    'Direction': 'Short',
                    'Entry': entry, 'StopLoss': sl, 'TakeProfit': tp,
                    'Risk': risk, 'BOSIndex': i, 'RetestIndex': retest_idx
                })
                break

    return trades


# ============================================================
# 5. MASTER FUNCTION — run all detection
# ============================================================
def run_detection(data, lookback=LOOKBACK, risk_reward=RISK_REWARD,
                   retest_window=RETEST_WINDOW, retest_tolerance=RETEST_TOLERANCE):
    """Single entry point: takes raw OHLC data, returns enriched data + raw trade signals."""
    data = data.copy().reset_index(drop=True)
    data['SwingHigh'], data['SwingLow'] = detect_swings(data, lookback)
    data['BOS_Bullish'], data['BOS_Bearish'], data['BOS_Level'] = detect_bos(data)

    sweep_trades = detect_liquidity_sweep_trades(data, risk_reward)
    retest_trades = detect_break_retest_trades(data, risk_reward, retest_window, retest_tolerance)

    all_trades = sweep_trades + retest_trades
    return data, all_trades


if __name__ == "__main__":
    from sample_data import generate_sample_data
    sample = generate_sample_data(n=500, seed=42)

    enriched, trades = run_detection(sample)
    print(f"Total trade signals found: {len(trades)}")
    for t in trades[:5]:
        print(t)
