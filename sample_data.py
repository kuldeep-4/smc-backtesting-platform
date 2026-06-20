"""
sample_data.py
----------------
Generates realistic BTC-style OHLC sample data for testing, when no
CSV is uploaded. Uses trending phases (not pure random walk) so the
data produces realistic, "tradeable" candle bodies — closer to real
market behavior than flat random noise.

Author: Kuldeep Singh Rajput
"""

import numpy as np
import pandas as pd


def generate_sample_data(n=500, start_price=65000.0, seed=42, freq='h'):
    np.random.seed(seed)
    price = start_price
    closes = [price]
    trend = 0.0

    for i in range(n - 1):
        # Trend persists for ~40-candle stretches, then can flip.
        # This creates believable swing structure and clean directional
        # candles, instead of pure noise where every candle is a doji.
        if i % 40 == 0:
            trend = np.random.choice([-1, 1]) * np.random.uniform(0.0008, 0.0018)
        price = price * (1 + trend + np.random.normal(0, 0.0025))
        closes.append(price)

    closes = np.array(closes)
    highs = closes * (1 + np.random.uniform(0.0008, 0.003, n))
    lows = closes * (1 - np.random.uniform(0.0008, 0.003, n))
    opens = np.roll(closes, 1)
    opens[0] = closes[0]

    return pd.DataFrame({
        'Datetime': pd.date_range(start='2026-01-01', periods=n, freq=freq),
        'Open': opens, 'High': highs, 'Low': lows, 'Close': closes
    })
