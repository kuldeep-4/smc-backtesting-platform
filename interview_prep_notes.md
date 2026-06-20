# SMC Backtesting Platform — Interview Prep

## 1. One-line pitch
Built a modular algorithmic backtesting platform in Python that detects
two Smart Money trading setups, simulates each trade with defined
Entry/Stop-Loss/Take-Profit levels, and reports full strategy
performance — win rate, expectancy, profit factor, and equity curve —
through an interactive Streamlit dashboard.

## 2. The 2-minute walkthrough (practice out loud)
"I trade BTC and forex using Smart Money Concepts, and I wanted to go
beyond just detecting patterns — I wanted to actually backtest them like
a real trading system, with defined risk.

The project has two setups. Liquidity Sweep is a reversal setup: price
wicks beyond a swing high or low, grabbing stop-loss liquidity, but
closes back inside — that's a trap. I wait for a strong confirmation
candle afterward — one where the body is more than half the total
candle range, so I'm filtering out weak, indecisive candles — and that
confirmation candle's close becomes my entry.

Break + Retest is a continuation setup: price closes beyond a swing
level — a Break of Structure — then comes back to retest that level,
and I wait for a strong rejection candle there before entering in the
breakout direction.

For both setups, Stop Loss is placed at the sweep or retest extreme,
and Take Profit is a multiple of that risk — I use 2R, meaning I'm
risking 1 unit to make 2.

Then the backtest engine walks forward candle by candle from each
entry and checks whether price hits the Take Profit or Stop Loss
first. If a single candle touches both levels, I conservatively assume
Stop Loss hit first, since you can't know the exact order within a
candle from OHLC data alone.

From there I calculate standard performance metrics — win rate,
expectancy, profit factor, max consecutive wins and losses — and plot
an equity curve in R-multiples, which shows whether the system is
actually profitable over a sequence of trades, independent of position
size.

Everything is wrapped in a Streamlit dashboard where you can upload
your own price data as a CSV and it runs the whole pipeline live."

## 3. Why this project, in your words
"This isn't just pattern-spotting anymore — it's testing whether a
trading idea has a real statistical edge, with proper risk management
baked in. That mindset — define a hypothesis, simulate it rigorously,
measure it with the right metrics — is exactly the kind of thinking
I'd bring to a data analyst role."

## 4. Architecture — be ready to explain the file split
- `sample_data.py` — test data generator (not used if you upload a CSV)
- `core_detection.py` — finds swings/sweeps/BOS/retests, builds raw
  Entry/SL/TP signals. Does NOT know if a trade wins or loses.
- `backtest_engine.py` — simulates each signal forward, decides Win/Loss
- `performance_analytics.py` — turns the trade log into metrics
- `chart_builder.py` — visualization only
- `dashboard.py` — UI layer, calls the other modules in sequence

**If asked "why split into separate files":** separation of concerns —
detection logic, backtest simulation, analytics, and UI are different
responsibilities. This makes each piece independently testable (I can
run `core_detection.py` alone and check signals look right, before
trusting the backtest engine) and easier to debug — a software
engineering practice, not just a trading one.

## 5. Likely follow-up questions + how to answer

**Q: Why a 50% body-to-range filter for confirmation candles?**
A: A bullish-closing candle with a tiny body and huge wicks shows
indecision, not real momentum — likely noise. Requiring the body to be
more than half the range filters for actual conviction behind the move.

**Q: Why assume Stop Loss hits first when both SL and TP are touched in
the same candle?**
A: From OHLC data you can't know the exact intra-candle price path —
which level got touched first. Assuming the worst case (SL first) is
the conservative, honest choice — it avoids the backtest looking better
than it really would be in live trading.

**Q: What's R multiple and why use it instead of just dollar P&L?**
A: R normalizes for risk — a win at 2R means you made twice what you
risked, regardless of position size. It lets you judge if the SYSTEM
itself works, separate from how much money you put behind each trade.
That's standard practice in trading performance evaluation.

**Q: What's expectancy and why does it matter more than win rate alone?**
A: Win rate alone is misleading — a 30% win rate can still be very
profitable if wins are much bigger than losses. Expectancy combines
win rate AND average win/loss size into one number: the average R you
expect to make per trade, long-run. It's the real test of whether a
strategy is worth trading.

**Q: How would you extend or improve this?**
A: Backtest on my own real trade history instead of generated data;
add position sizing / account-level P&L simulation, not just R-multiples;
add walk-forward testing (train assumptions on one period, validate
on a later unseen period) to check the strategy isn't overfit to one
dataset; add multi-timeframe confirmation since I trade 15-min and
1-hour together in practice.

**Q: Did you use AI tools to build this?**
A: Be honest: "Yes — I designed every trading rule myself since these
are setups from my own trading, but I used an AI assistant for the
Python implementation, especially structuring it into clean modules.
I made sure I understood and could trace through every function before
relying on it, since I need to be able to defend the logic, not just
the code."

**Q: Your win rate/profit factor looks really strong (or really weak) —
is that realistic?**
A: Be honest about sample data: "This run used generated sample data
with trending phases, which tends to favor trend-following setups like
Break+Retest — so these numbers shouldn't be taken as proof the
strategy works in live markets. The real value is the methodology: I'd
want to run this on months of my actual trade history before trusting
any number here for real capital."

## 6. Before the interview — what to actually trace by hand
You don't need to memorize every line. Focus your limited prep time on
being able to explain, in your own words, with a tiny hand-drawn example
if needed:
1. The difference between a sweep candle and a confirmation candle
2. How SL and TP are calculated from Entry + Risk
3. The "SL first" conservative rule in the backtest engine
4. What expectancy and profit factor mean, in plain English

If a question goes deeper into Streamlit/Plotly specifics, it's fine to
say: "That part is UI/visualization — I used Streamlit for the
dashboard framework and Plotly for the interactive chart. The core
logic I'm confident explaining in depth is the detection and backtest
modules."

## 7. Run it before the interview
```bash
pip install streamlit plotly pandas numpy
streamlit run dashboard.py
```
Test with the sample data first, then try your own CSV if you have
real BTC/USDT OHLC data exported from somewhere (Binance, TradingView
export, etc.) — even a small real dataset makes the "I tested this on
my own data" story stronger.
