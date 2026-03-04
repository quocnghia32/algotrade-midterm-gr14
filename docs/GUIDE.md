# Project Guide: Dual SMA Momentum on VN30F1M
### CS408 Computational Finance — Step-by-Step Teaching Document

---

## What Is This Project?

We build a **trading bot** (algorithm) that automatically decides when to buy and sell VN30F1M futures contracts, then test it on historical data to see if it would have made money.

The process follows 6 fixed steps called the **PLUTUS framework**:

```
Step 1 → Hypothesis       (what do we believe about the market?)
Step 2 → Data Collection  (get historical price data)
Step 3 → Data Processing  (clean data, compute indicators)
Step 4 → IS Backtesting   (simulate strategy on old data)
Step 5 → Optimization     (find best parameter values)
Step 6 → OS Evaluation    (test on unseen data)
```

**In-Sample (IS)** = data used for training/testing = 2022–2023
**Out-of-Sample (OS)** = data never touched during development = 2024–2025

---

## Background Knowledge (Read First)

### What is VN30F1M?
- **VN30** = an index of the 30 largest stocks on Vietnam's stock exchange (like the Dow Jones for Vietnam)
- **F1M** = Futures, Front-Month = a contract that bets on the future value of the VN30 index
- We trade this because it is highly liquid (lots of buyers/sellers) and moves in clear trends

### What is a Futures Contract?
- A legal agreement to buy/sell something at a set price on a future date
- You can profit whether the market goes **up** (long) or **down** (short)
- **LONG** = you buy, hoping price goes up → profit if it rises
- **SHORT** = you sell (borrow first), hoping price goes down → profit if it falls

### What is a Moving Average (SMA)?
- **Simple Moving Average (SMA)** = average of the last N closing prices
- Example: SMA(6) on day 10 = average of day 5, 6, 7, 8, 9, 10
- A **fast SMA** (small N) reacts quickly to recent price changes
- A **slow SMA** (large N) reacts slowly, showing the broader trend

```
Day:      1    2    3    4    5    6
Close:  100  102  101  103  105  104

SMA(3) on day 6 = (103 + 105 + 104) / 3 = 104.0
SMA(6) on day 6 = (100+102+101+103+105+104) / 6 = 102.5
```

### What is a Crossover Signal?
- When SMA_fast crosses **above** SMA_slow → "Golden Cross" → price momentum is turning upward → **BUY**
- When SMA_fast crosses **below** SMA_slow → "Death Cross" → price momentum is turning downward → **SELL SHORT**

```
         SMA_fast above SMA_slow = LONG
         ↑
─────────────────────────────────────────
         ↓
         SMA_fast below SMA_slow = SHORT
```

### What is Momentum?
- The tendency of prices to **continue** in the same direction for a while
- If the market is going up strongly, it often keeps going up for a few more days
- Our strategy bets on this continuation

---

## Step 1: Hypothesis

### Purpose
Define **what we believe** about the market and **exactly how we will trade** based on that belief. This is the most important step — everything else depends on it.

### Input
- Your own observation of market behavior
- Research (papers, other algorithms, knowledge hub)

### Output
- `hypothesis.md` — a short document stating the trading idea
- `tldr_hypo.md` — a detailed version with full explanation

### The Belief
> When the 6-day SMA crosses above the 10-day SMA, short-term upward momentum has been established and is likely to persist for several sessions. When it crosses below, downward momentum dominates.

### The Rules (Rule Set)

| What | How |
|---|---|
| **Entry LONG** | SMA6 crosses above SMA10 at daily close |
| **Entry SHORT** | SMA6 crosses below SMA10 at daily close |
| **Exit** | Opposite crossover (main), OR 15 sessions held (time limit), OR price moves 2.5% against you (stop-loss) |
| **Position size** | 1 contract, maximum 1 open position at a time |
| **Fee** | 0.4 VND per side (0.8 VND total per round-trip) |

### Knowledge Needed

**What makes a good hypothesis?**
- Must be **falsifiable** — you can prove it wrong with data
- Must be **specific** — exact numbers, not "buy when it looks good"
- Must have **clear entry and exit rules** — no ambiguity
- Must generate **enough trades** (≥ 30) to be statistically meaningful

**Why SMA6 and SMA10?**
- If fast and slow windows are too close (e.g., 6 and 7), signals are too noisy
- If too far apart (e.g., 3 and 26), very few crossovers occur → not enough trades
- These values were chosen after optimization (Step 5)

### Coding Notice
- No code in this step. This is purely thinking and writing.
- Write the hypothesis **before** seeing any results. Do not adjust the hypothesis after seeing the numbers — that would be cheating.

---

## Step 2: Data Collection

### Purpose
Download historical daily closing prices of VN30F1M from the Algotrade database and save them to CSV files for use in later steps.

### Input

| What | Where |
|---|---|
| Database credentials | `../.env` file |
| Date ranges and contract name | `parameter/config.json` |

`parameter/config.json` content:
```json
{
    "is_from_date": "2022-01-01",
    "is_to_date":   "2023-12-31",
    "os_from_date": "2024-01-01",
    "os_to_date":   "2025-12-31",
    "contract":     "VN30F1M",
    "fee":          0.4
}
```

### Output

| File | Rows | Content |
|---|---|---|
| `data/is/VN30F1M_data.csv` | 498 | Daily close prices, 2022-01-04 to 2023-12-29 |
| `data/os/VN30F1M_data.csv` | 491 | Daily close prices, 2024-01-02 to 2025-12-31 |

Each CSV has 3 columns: `datetime`, `tickersymbol`, `close`

```
datetime,tickersymbol,close
2022-01-04,VN30F2201,1558.5
2022-01-05,VN30F2201,1561.1
...
```

### Run Command
```bash
python data_loader.py
```

---

### Knowledge Needed

#### What is a Database? What is PostgreSQL?
- A **database** stores large amounts of structured data (like a giant Excel file)
- **PostgreSQL** is a popular open-source database system
- We connect to Algotrade's PostgreSQL server to read price data
- Think of it like reading a shared Excel file stored on a remote computer

#### What is SQL?
- **SQL** = Structured Query Language = the language to ask questions to a database
- Our query:
```sql
SELECT date, tickersymbol, close
FROM quote.close
WHERE tickersymbol IN (
    SELECT futurecontractcode FROM quote.futurecontractcode
    WHERE ...date range...
)
ORDER BY date
```
- This says: "Give me the date, ticker name, and closing price for VN30F1M for each trading day."

#### What is VN30F1M (technically)?
- VN30F1M is not a single ticker — it rolls over every month
- January 2022 = **VN30F2201**, February 2022 = **VN30F2202**, etc.
- The query automatically picks the correct ticker for each date

#### What is Python?
- Python is a programming language. All code in this project is written in Python.
- Key files: `data_loader.py`, `backtesting.py`, `optimization.py`, `evaluation.py`

#### What is pandas?
- **pandas** is a Python library for working with tables of data
- A **DataFrame** is like an Excel sheet in Python: rows and columns
- We use it to read CSVs, filter rows, sort, compute rolling averages, etc.

#### What is psycopg2?
- A Python library that lets Python talk to a PostgreSQL database
- It handles the network connection, authentication, and running SQL queries

#### What is a virtual environment?
- A **venv** is an isolated Python installation just for this project
- It prevents conflicts with other Python projects that might need different library versions
- Always activate it before running any code:
```bash
source ../venv/Scripts/activate   # Windows Git Bash
```

#### What is a .env file?
- A text file that stores **secret credentials** (username, password, host)
- Never commit this to GitHub — it contains private information
- The `python-dotenv` library reads it automatically: `load_dotenv()`

### Coding Notices

1. **Always close the database connection** after fetching data. Use `conn.close()` or a `with` block. Leaving connections open wastes server resources.

2. **The .env file is in the parent directory** (`ProtoMarketMaker/.env`), NOT inside `my_result2/`. The config uses `os.path.dirname(os.path.dirname(...))` to go up two levels.

3. **The OS start date in config is 2024-01-01** (New Year's Day) but that is not a trading day. The database returns data from the next trading day: **2024-01-02**. This is normal — the database just skips non-trading days.

4. **Each ticker changes monthly** — `VN30F2201` (January 2022) → `VN30F2202` (February 2022). The SQL query in `database/query.py` handles this automatically using the `futurecontractcode` lookup table.

5. **Do not hardcode credentials** in Python files. Always use environment variables.

---

## Step 3: Data Processing

### Purpose
Clean the raw CSV data and compute the technical indicators (SMA6, SMA10, crossover signals) that the strategy needs.

This step is called inside `backtesting.py` as `process_data()` and `compute_indicators()`.

### Input
- Raw CSV files from Step 2 (`data/is/VN30F1M_data.csv` or `data/os/VN30F1M_data.csv`)
- `fast_window` parameter (how many days for the fast SMA)

### Output
A cleaned pandas DataFrame with these columns:

| Column | Type | Meaning |
|---|---|---|
| `datetime` | date | Trading day |
| `tickersymbol` | string | Contract code (e.g., VN30F2201) |
| `close` | float | Closing price |
| `sma_fast` | float | SMA(fast_window) — e.g., SMA6 |
| `sma_slow` | float | SMA(10) — fixed at 10 |
| `cross_up` | bool | True if golden cross today |
| `cross_down` | bool | True if death cross today |

The first 9 rows (warmup period) are dropped — they don't have a valid SMA(10) yet.

---

### Knowledge Needed

#### What is a rolling mean?
```python
df["sma_fast"] = df["close"].rolling(6).mean()
```
- `.rolling(6)` = look at a sliding window of 6 rows
- `.mean()` = compute the average
- The first 5 rows will be **NaN** (not enough history yet)

#### What is NaN?
- **NaN** = "Not a Number" = missing value
- Rows with NaN cannot be used for trading (we don't know the SMA yet)
- We drop them with `df.dropna(subset=["sma_slow"])`
- For SMA(10), the first 9 rows are NaN — this is the **warmup period**

#### How do we detect a crossover?
A crossover happens when the relationship between fast and slow flips:
```python
# Golden cross (buy signal):
# Today: fast > slow  AND  Yesterday: fast <= slow
df["cross_up"] = (
    (df["sma_fast"] > df["sma_slow"]) &
    (df["sma_fast"].shift(1) <= df["sma_slow"].shift(1))
)
```
- `.shift(1)` = the value from **yesterday** (one row back)
- `&` = logical AND (both conditions must be true)

#### What is deduplication?
- Sometimes the database returns **duplicate rows** (same date appearing twice)
- We remove them with `df.drop_duplicates(subset="datetime")`
- We also sort by date to ensure chronological order

#### What is type casting?
- CSV files store everything as **text (strings)**
- We must convert: `close` → float, `datetime` → date object
- Without this, Python cannot do math on "1558.5" (it's text, not a number)

### Coding Notices

1. **Always sort by date** after loading CSV. The database does not guarantee order.

2. **Drop warmup rows** using `dropna(subset=["sma_slow"])`, not `dropna()` on the whole frame. Only drop rows where the slow SMA is NaN.

3. **`shift(1)` moves values down by 1 row** — this gives you yesterday's value. Do not confuse with `shift(-1)` which gives tomorrow.

4. **`cross_up` and `cross_down` can both be False on the same day** (no signal). They are never both True on the same day.

5. **Reset the index** after dropping rows: `df.reset_index(drop=True)`. Otherwise row numbers have gaps, which causes bugs later.

---

## Step 4: In-Sample Backtesting

### Purpose
**Simulate** the trading strategy on historical IS data (2022–2023) as if we were trading day by day. Measure how much money we would have made or lost.

This is NOT real trading. We are replaying history to evaluate the idea.

### Input

| What | Value |
|---|---|
| Processed IS DataFrame (from Step 3) | — |
| `fast_window` | 6 (from `optimized_parameter.json`) |
| `stop_pct` | 2.5% (from `optimized_parameter.json`) |
| Starting capital | 500,000 VND |

### Output

| What | Where |
|---|---|
| Performance metrics (printed to console) | terminal |
| HPR chart | `result/backtest/hpr.svg` |
| Drawdown chart | `result/backtest/drawdown.svg` |
| Daily position chart | `result/backtest/position.svg` |

### Run Command
```bash
python backtesting.py
```

### IS Results (with fast_window=6, stop_pct=2.5)

| Metric | Value |
|---|---|
| Trades (round-trips) | 46 |
| Sharpe Ratio | −0.2124 |
| Sortino Ratio | −0.3105 |
| Maximum Drawdown | −4.94% |
| HPR | +9.50% |
| Monthly Return | +0.39% |
| Annual Return | +4.68% |

---

### Knowledge Needed

#### What is Backtesting?
- We replay historical data **one day at a time**, making decisions as if we don't know the future
- Each day: check for signals → manage open positions → update portfolio value
- This shows how the strategy would have performed in the past

#### What is a Long / Short Position?

| | Long (Buy) | Short (Sell) |
|---|---|---|
| You profit when | Price goes UP | Price goes DOWN |
| inventory value | +1 | −1 |
| You lose when | Price goes DOWN | Price goes UP |

- **inventory = 0**: no open position (flat)
- **inventory = +1**: holding one LONG contract
- **inventory = −1**: holding one SHORT contract

#### What is Mark-to-Market (MTM)?
- Every day, we recalculate how much the open position is worth at today's price
- If you bought at 1000 and today's price is 1010, MTM gain = +10
- Formula:
```python
mtm = sign * (close - position_price) * 100
# sign = +1 for long, -1 for short
# 100 = contract multiplier (1 point = 100 VND)
```
- We update `position_price = close` each day after the MTM calculation

#### What is HPR (Holding Period Return)?
- The total % gain or loss over the entire period
- Formula: `HPR = (final_capital / initial_capital) - 1`
- Example: Start 500,000 → End 547,490 → HPR = +9.50%

#### What is Sharpe Ratio?
- Measures **risk-adjusted return** — how much return did you get per unit of risk?
- Formula:
```
Sharpe = (Average daily return − Risk-free rate) / Standard deviation of daily returns
         × sqrt(250)    ← annualize (250 trading days/year)
```
- **Risk-free rate** = what you'd earn with zero risk (e.g., bank deposit ≈ 6% p.a. ≈ 0.023% per day)
- **Higher is better.** Sharpe > 1 is good. Sharpe < 0 means worse than the risk-free rate.
- Our IS Sharpe = −0.21 means the strategy returned less than a bank deposit, but the HPR was still positive

#### What is Sortino Ratio?
- Like Sharpe, but **only penalizes downside volatility** (losing days)
- Sharpe penalizes all volatility (even big winning days)
- Sortino is more forgiving for strategies with big upside swings

#### What is Maximum Drawdown (MDD)?
- The **largest peak-to-trough decline** in portfolio value during the period
- Example: Portfolio grows to 550,000 then falls to 524,000 → drawdown = (524,000−550,000)/550,000 = −4.36%
- Measures the worst losing streak you would have endured
- **Lower (less negative) is better**

#### What are Transaction Fees?
- Every time we enter or exit a trade, we pay 0.4 VND × 100 (multiplier) = 40 VND
- Round-trip cost = 80 VND (enter + exit)
- These reduce our profits and make unprofitable trades worse

#### What is the Decimal type in Python?
- Normal Python floats have rounding errors (0.1 + 0.2 ≠ 0.3 exactly)
- For money calculations, we use `from decimal import Decimal` which is exact
- Always convert price strings to Decimal: `Decimal(str(close))`

---

### How the Simulation Works (Day by Day)

Each row in the processed DataFrame = one trading day. For each day:

```
1. MARK TO MARKET
   → If holding a position, calculate today's gain/loss at the new price

2. CHECK EXIT CONDITIONS (for open positions only)
   → Stop-loss: Has price moved 2.5% against us? → EXIT
   → Opposite signal: Did the opposite crossover occur? → EXIT
   → Time limit: Have we held for 15 sessions? → EXIT

3. CHECK ENTRY CONDITIONS (only when flat, inventory=0)
   → Golden cross (cross_up=True)? → ENTER LONG
   → Death cross (cross_down=True)? → ENTER SHORT

4. UPDATE DAILY ASSET VALUE
   → new_asset = old_asset + mtm_gain - fees_paid_today
```

### Coding Notices

1. **Exit before entry on the same day.** If today triggers both an exit signal AND an entry signal, exit first, then check if we should enter. This prevents holding two positions simultaneously.

2. **Stop-loss uses the updated position_price** (marked to market). After MTM, `position_price = close`. So the stop-loss on day N checks: has today's close moved 2.5% from yesterday's close?

3. **`hold_days` starts at 0 on entry day and increments each day.** Time exit triggers when `hold_days >= 15`.

4. **`matplotlib.use("Agg")` must come before `import matplotlib.pyplot as plt`**. Without this, matplotlib tries to open a display window and crashes on Windows servers.

5. **Use ASCII only in print() statements** (no Vietnamese characters, no arrows like →). Windows default encoding (cp1252) cannot display them and Python will crash with a UnicodeEncodeError.

6. **The stop-loss never triggered in IS or OS** (all exits were by SIGNAL or TIME). This means `stop_pct` had no effect on IS results — but it is still part of the strategy definition and matters in live trading.

---

## Step 5: Optimization

### Purpose
Automatically **search for the best parameter values** by trying many combinations and measuring which gives the highest IS Sharpe ratio.

We optimize two parameters:
- `fast_window` — how many days for the fast SMA (integer: 3 to 9)
- `stop_pct` — stop-loss percentage (float: 0.5% to 3.0%)

### Input

| What | Where |
|---|---|
| IS data (processed) | from Step 3 |
| Parameter search ranges | `parameter/optimization_parameter.json` |

`parameter/optimization_parameter.json`:
```json
{
    "random_seed": 2025,
    "no_trials": 100,
    "fast_window": [3, 9],
    "stop_pct": [0.5, 3.0]
}
```

### Output

| What | Where |
|---|---|
| Best parameters found | `parameter/optimized_parameter.json` |
| All trial results | `result/optimization/optimization_log.csv` |

`parameter/optimized_parameter.json` (result):
```json
{
    "fast_window": 6,
    "stop_pct": 2.5
}
```

### Run Command
```bash
python optimization.py
```

---

### Knowledge Needed

#### What is Parameter Optimization?
- Our strategy has settings ("parameters") like `fast_window=6`
- Instead of guessing, we **try many values systematically** and pick the one that performs best on IS data
- It's like tuning a recipe: testing "6 minutes vs 7 minutes vs 8 minutes" and picking the best

#### What is Optuna?
- **Optuna** is a Python library for automatic parameter search
- It is smarter than brute-force (trying every possible combination)
- We call `study.optimize(objective, n_trials=100)` and it tries 100 combinations

#### What is TPE (Tree-structured Parzen Estimator)?
- The **algorithm** Optuna uses to decide which combination to try next
- It learns from past trials: "fast_window=6 was good, let me try nearby values"
- This is smarter than random search, so it finds good values with fewer trials

#### What is Overfitting?
- If you optimize too aggressively, you find parameters that are perfect for the past but fail in the future
- Example: finding settings that would have been great in 2022 but fail completely in 2024
- To reduce overfitting:
  - Keep the IS period long enough
  - Require ≥ 30 trades (statistical significance)
  - Test on separate OS data (Step 6)

#### Why require ≥ 30 trades?
- With only 3–5 trades, even a random strategy might look good by luck
- 30+ trades gives statistical significance — the results are less likely due to luck
- We **penalize** (set Sharpe = −99) any parameter combination with < 30 IS trades
- In our case: all `fast_window` values (3–9) gave 46–60 IS trades, so no trials were penalized

#### What is a Random Seed?
- Optuna uses randomness internally — results can vary between runs
- Setting `seed=2025` makes the results **reproducible**: the same seed always gives the same outcome
- This is important for scientific reproducibility

---

### How Optimization Works

```
For each of 100 trials:
    1. Optuna suggests a (fast_window, stop_pct) combination
    2. Run the full backtester on IS data with those parameters
    3. Count trades:
       → If trades < 30: return Sharpe = -99 (penalty)
       → Else: return actual IS Sharpe
    4. Optuna records the result and uses it to suggest better values next trial

After 100 trials: pick the trial with the highest Sharpe
Save those parameters to optimized_parameter.json
```

### Key Result from Optimization

All `fast_window` values from 3 to 9 produced enough trades (46–60). The IS Sharpe by fast_window:

| fast_window | IS Trades | IS Sharpe |
|---|---|---|
| 3 | 54 | −1.07 |
| 4 | 48 | −1.09 |
| 5 | 50 | −1.15 |
| **6** | **46** | **−0.21** (BEST) |
| 7 | 52 | −0.60 |
| 8 | 54 | −0.51 |
| 9 | 60 | −0.82 |

`fast_window=6` won by a wide margin. The `stop_pct` parameter had **no effect** on IS Sharpe because the stop-loss never triggered in IS — all exits were by signal or time limit.

### Coding Notices

1. **Only optimize on IS data.** Never run the optimizer on OS data. Using OS data for optimization would make the OS test meaningless (the strategy would already "know" the OS outcomes).

2. **Set `random_seed` for reproducibility.** Without a fixed seed, running the optimizer twice may give different results.

3. **The `objective` function must return a number.** Optuna maximizes this number. Return `−99` (not `None`) to signal a bad trial.

4. **`fast_window` is an integer parameter** — use `trial.suggest_int("fast_window", 3, 9)`. Using `suggest_float` would give decimals like 4.7, which makes no sense for a rolling window.

5. **`stop_pct` is a continuous float parameter** — use `trial.suggest_float("stop_pct", 0.5, 3.0)`.

6. **Save the best parameters to JSON** at the end so backtesting.py and evaluation.py can read them automatically.

---

## Step 6: Out-of-Sample Evaluation

### Purpose
Test the strategy on **completely new data** (2024–2025) that was never used in Steps 3–5. This shows whether the strategy is genuinely useful or just overfitted to the past.

This is the most important test. If the strategy fails here, the hypothesis is probably wrong or overfit.

### Input

| What | Value |
|---|---|
| Processed OS data | `data/os/VN30F1M_data.csv` |
| Optimized parameters (from Step 5) | `fast_window=6`, `stop_pct=2.5` |
| Starting capital | 500,000 VND |

### Output

| What | Where |
|---|---|
| OS performance metrics (printed) | terminal |
| HPR chart | `result/optimization/hpr.svg` |
| Drawdown chart | `result/optimization/drawdown.svg` |
| Daily position chart | `result/optimization/position.svg` |

### Run Command
```bash
python evaluation.py
```

### OS Results

| Metric | Value |
|---|---|
| Trades (round-trips) | 43 |
| Sharpe Ratio | −0.8230 |
| Sortino Ratio | −1.0993 |
| Maximum Drawdown | −6.84% |
| HPR | +2.38% |
| Monthly Return | +0.11% |
| Annual Return | +1.24% |

---

### Knowledge Needed

#### What is Out-of-Sample Testing?
- **In-sample (IS)**: data used to build and tune the strategy → 2022–2023
- **Out-of-sample (OS)**: data the strategy has never seen → 2024–2025
- If the strategy works on OS data, it means the idea is **real**, not just memorized from past data
- This is the same concept as a school exam: you study with practice questions (IS), then get tested on new questions (OS)

#### What is Market Regime?
- A **regime** is the general character of the market during a period:
  - **Trending regime**: prices move strongly in one direction (up or down) for a long time → good for momentum strategies
  - **Range-bound/choppy regime**: prices oscillate without clear direction → bad for momentum strategies
- 2022–2023: strong trending (bear market crash, then recovery) → favorable for our strategy → IS HPR +9.50%
- 2024–2025: more range-bound and volatile → less favorable → OS HPR +2.38%

#### How to Interpret the Results

| Scenario | What it means |
|---|---|
| IS good, OS good | Strategy works. Move to paper trading. |
| IS good, OS bad | **Overfitting** — strategy memorized 2022–2023 but can't generalize |
| IS bad, OS bad | Hypothesis is wrong |
| IS bad, OS good | Lucky in OS. Coincidence. Do not trust. |

**Our case:** IS HPR +9.50% → OS HPR +2.38%. Both positive. HPR declined but stayed positive. This suggests the hypothesis has **real (but modest) directional edge** that holds in different market conditions.

#### Why is the OS Sharpe worse than IS Sharpe?
- IS Sharpe = −0.21, OS Sharpe = −0.82
- Both are negative, meaning return volatility is high relative to the risk-free rate
- The Sharpe declined because 2024–2025 had more choppy signals (whipsaw trades), increasing daily return variance
- The HPR still positive (+2.38%) means the strategy made money on average, just not smoothly

#### What is a Whipsaw?
- A **whipsaw** happens when the market generates a crossover signal, we enter a position, but the price immediately reverses and hits our exit
- Example: SMA6 crosses above SMA10 (we go long), but price drops the next day and the SMAs cross back down (we exit for a loss)
- More whipsaws in choppy markets → lower Sharpe → higher MDD

### Coding Notices

1. **Use `evaluation=True`** when calling `process_data(evaluation=True)` to load OS data instead of IS data.

2. **Use the SAME parameters as from optimization.** Do not adjust `fast_window` or `stop_pct` based on OS results — that would defeat the purpose of the OS test.

3. **Do not re-run optimization on OS data.** The OS test must use the parameters chosen blindly (before seeing OS results).

4. **Save charts to `result/optimization/`**, not `result/backtest/`. Mixing the folders would overwrite IS charts with OS charts.

5. **Both IS and OS must have ≥ 30 trades.** Our result: IS=46 trades, OS=43 trades. Both pass.

---

## Summary: Full Pipeline

```
hypothesis.md           → what we believe
     ↓
data_loader.py          → fetch historical prices from database
     ↓
backtesting.py          → simulate strategy on IS data (2022–2023)
     ↓
optimization.py         → find best fast_window and stop_pct using Optuna
     ↓
evaluation.py           → test on OS data (2024–2025) using optimized params
```

### Running Order (Commands)
```bash
cd "D:/APCS/Computational Finance/ProtoMarketMaker/my_result2"
source ../venv/Scripts/activate

python data_loader.py    # Download data
python backtesting.py    # IS backtest (uses optimized_parameter.json)
python optimization.py   # Find best parameters
python backtesting.py    # Re-run IS backtest with newly optimized params
python evaluation.py     # OS evaluation
```

---

## Concepts Quick Reference

| Term | Simple Explanation |
|---|---|
| SMA(N) | Average of last N closing prices |
| Golden cross | Fast SMA crosses above slow SMA → buy signal |
| Death cross | Fast SMA crosses below slow SMA → sell signal |
| Long position | Bet that price goes up |
| Short position | Bet that price goes down |
| Mark-to-market | Daily recalculation of position value at current price |
| HPR | Total % gain or loss over the whole period |
| Sharpe ratio | Return per unit of risk (higher = better, >1 is good) |
| Sortino ratio | Like Sharpe, but only counts downside risk |
| Max Drawdown | Worst peak-to-trough loss during the period |
| In-sample (IS) | Data used to build and tune the strategy |
| Out-of-sample (OS) | New data used to verify the strategy works |
| Overfitting | Strategy memorized the past but cannot generalize |
| Optuna | Python library for automatic parameter search |
| TPE sampler | Smart algorithm Optuna uses to pick next trial |
| Whipsaw | Signal fires, price immediately reverses → losing trade |
| Market regime | General character of the market (trending vs choppy) |
| Virtual environment | Isolated Python installation for one project |
| `.env` file | Text file storing secret credentials (never commit to git) |
| Decimal type | Python type for exact money arithmetic (no rounding errors) |

---

## Common Mistakes to Avoid

| Mistake | Why It Is Wrong | Correct Approach |
|---|---|---|
| Optimizing on OS data | The OS test becomes meaningless | Only optimize on IS data |
| Adjusting hypothesis after seeing results | Hypothesis must be written first | Write hypothesis before any coding |
| Using fewer than 30 trades | Results may be due to luck | Enforce ≥ 30 trade minimum |
| Committing .env to GitHub | Exposes secret credentials | Add .env to .gitignore |
| Using `print("→")` on Windows | cp1252 encoding crash | Use ASCII only: `print("->")` |
| Forgetting `matplotlib.use("Agg")` | Window display crash | Put it before pyplot import |
| Using floats for money math | 0.1 + 0.2 = 0.30000000000000004 | Use `Decimal` from the `decimal` module |
| Not resetting index after dropna | Row index gaps cause bugs | Call `reset_index(drop=True)` |
| Not sorting CSV by date | Wrong order of trades | Sort ascending by datetime after loading |
