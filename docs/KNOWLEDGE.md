# KNOWLEDGE.md — my_result2 Full Context
> Read this file at the start of any session to have complete context about this project.
> Last verified: 2026-03-04. All results confirmed by actually running the code.

---

## 1. What This Project Is

**Course:** CS408 Computational Finance / Algorithmic Trading — APCS, HCMUS 2025
**Assignment:** Midterm — implement a trading strategy through Step 6 (Out-of-Sample Backtesting) following the PLUTUS framework
**Strategy:** Dual SMA Momentum on VN30F1M (daily close prices)
**Status:** Steps 1–6 fully implemented, results verified, reports written

**my_result2** is the student's second strategy repo. The first attempt (`my_result/`) used Z-score mean-reversion and got negative IS profit. This repo implements a momentum strategy which achieves positive HPR in both IS and OS.

---

## 2. Repository Root

```
D:\APCS\Computational Finance\ProtoMarketMaker\my_result2\
```

Activate venv before running anything:
```bash
cd "D:/APCS/Computational Finance/ProtoMarketMaker/my_result2"
source ../venv/Scripts/activate
```

venv path: `D:\APCS\Computational Finance\ProtoMarketMaker\venv\`

---

## 3. Complete File Structure

```
my_result2/
├── KNOWLEDGE.md                          ← this file
├── README.md                             ← compact PLUTUS report
├── README2.md                            ← detailed PLUTUS report with Discussion sections
├── hypothesis.md                         ← short hypothesis (entry/exit rules)
├── tldr_hypo.md                          ← long hypothesis (context, sources)
├── GUIDE.md                              ← step-by-step teaching doc (beginner-friendly)
├── requirements.txt                      ← pinned: pandas/psycopg2/dotenv/matplotlib/numpy/optuna
│
├── data_loader.py                        ← Step 2: fetch from DB, save CSV
├── backtesting.py                        ← Step 3 (process_data) + Step 4 (run + plots)
├── optimization.py                       ← Step 5: Optuna search, saves optimized_parameter.json
├── evaluation.py                         ← Step 6: OS backtest using optimized params
│
├── config/
│   ├── __init__.py
│   └── config.py                         ← loads .env, exposes CONFIG / OPTIMIZATION_CONFIG / BEST_CONFIG
│
├── database/
│   ├── __init__.py
│   ├── query.py                          ← CLOSE_QUERY SQL string (only query we use)
│   └── data_service.py                   ← DataService class, get_close_price()
│
├── metrics/
│   ├── __init__.py
│   └── metric.py                         ← Metric class: sharpe_ratio, sortino_ratio, maximum_drawdown, hpr
│                                            get_returns(): monthly_return, annual_return
│
├── parameter/
│   ├── config.json                       ← IS/OS date ranges, contract name, fee
│   ├── optimization_parameter.json       ← search ranges, seed, trial count
│   └── optimized_parameter.json          ← BEST params saved by optimization.py
│
├── data/
│   ├── is/VN30F1M_data.csv               ← 498 rows, 2022-01-04 to 2023-12-29
│   └── os/VN30F1M_data.csv               ← 491 rows, 2024-01-02 to 2025-12-31
│
├── result/
│   ├── backtest/
│   │   ├── hpr.svg
│   │   ├── drawdown.svg
│   │   └── position.svg
│   └── optimization/
│       ├── hpr.svg
│       ├── drawdown.svg
│       ├── position.svg
│       └── optimization_log.csv          ← all 100 trial results (trial, fast_window, stop_pct, sharpe)
│
└── docs/
    ├── charts_and_metrics.md             ← detailed explanation of every metric and chart
    └── DATABASE_GUIDE.md                 ← DB schema, sample rows, SQL explained line by line
```

---

## 4. Strategy: Dual SMA Momentum

### Hypothesis
When the 6-day SMA of VN30F1M crosses above the 10-day SMA (golden cross), short-term upward momentum has established and tends to persist. When it crosses below (death cross), downward momentum dominates.

### Indicators
```python
SLOW_WINDOW = 10    # fixed, never changes
MAX_HOLD    = 15    # fixed max holding period in sessions

sma_fast = close.rolling(fast_window).mean()   # fast_window=6 (optimized)
sma_slow = close.rolling(10).mean()

cross_up   = (sma_fast > sma_slow) & (sma_fast.shift(1) <= sma_slow.shift(1))  # golden cross
cross_down = (sma_fast < sma_slow) & (sma_fast.shift(1) >= sma_slow.shift(1))  # death cross
```

### Entry / Exit Rules

| Event | Condition | Action |
|---|---|---|
| LONG entry | cross_up and inventory == 0 | Buy 1 contract |
| SHORT entry | cross_down and inventory == 0 | Sell short 1 contract |
| Signal exit | Opposite crossover fires | Close position |
| Time exit | hold_days >= 15 | Close position |
| Stop-loss | Price moves stop_pct% against entry | Close position |

### Fixed Constants
```python
FEE_PER_CONTRACT = Decimal("0.4") * Decimal("100")  # = 40 VND per side
MULTIPLIER       = Decimal("100")                     # 1 price point = 100 VND
RISK_FREE_DAILY  = Decimal("0.00023")                 # 6% p.a. / 250 = 0.023%/day
```

### Mark-to-Market (daily PnL)
```python
mtm = sign * (close - position_price) * 100
# sign = +1 for LONG, -1 for SHORT
position_price = close   # reset each day after MTM
```

### Daily simulation order (per row)
1. MTM: calculate unrealised gain/loss at today's close
2. Exit check: SL → opposite signal → time limit (in that priority)
3. Entry check: only if now flat (inventory == 0)
4. Update: `new_asset = cur_asset + mtm - fees_today`

---

## 5. Parameter Files (exact contents)

### `parameter/config.json`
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
Note: `os_from_date` is 2024-01-01 (holiday) but the actual first trading day in the CSV is 2024-01-02.

### `parameter/optimization_parameter.json`
```json
{
    "random_seed": 2025,
    "no_trials":   100,
    "fast_window": [3, 9],
    "stop_pct":    [0.5, 3.0]
}
```

### `parameter/optimized_parameter.json`
```json
{
    "fast_window": 6,
    "stop_pct":    2.5
}
```

---

## 6. Verified Results (run confirmed 2026-03-04)

### In-Sample (IS)
- Period: data rows 2022-01-04 to 2023-12-29 (498 rows); simulation starts 2022-01-17 (after 9-row SMA warmup)
- Parameters: fast_window=6, stop_pct=2.5, slow_window=10, max_hold=15

| Metric | Value |
|---|---|
| Trades (round-trips) | 46 |
| Sharpe Ratio (annualized) | −0.2124 |
| Sortino Ratio (annualized) | −0.3105 |
| Maximum Drawdown | −4.94% |
| HPR | +9.50% |
| Monthly Return | +0.39% |
| Annual Return | +4.68% |

IS exit reasons: 38 SIGNAL, 8 TIME, **0 STOP-LOSS**

### Optimization (Step 5)
- Optuna TPE, 100 trials, seed 2025
- fast_window: int in [3, 9]; stop_pct: float in [0.5, 3.0] step 0.1
- No trials were penalized (all fast_window 3–9 gave 46–60 IS trades)
- Best trial: trial #5 → fast_window=6, stop_pct=2.5, IS Sharpe=−0.2124

IS Sharpe by fast_window (all stop_pct tie at same Sharpe for fast_window=6):

| fast_window | IS Trades | IS Sharpe |
|---|---|---|
| 3 | 54 | −1.0723 |
| 4 | 48 | −1.0865 |
| 5 | 50 | −1.1530 |
| **6** | **46** | **−0.2124** ← best |
| 7 | 52 | −0.5966 |
| 8 | 54 | −0.5093 |
| 9 | 60 | −0.8177 |

**Critical finding:** All 48 trials with fast_window=6 achieve identical IS Sharpe (−0.2124) regardless of stop_pct. The stop-loss never triggered in IS — every exit was SIGNAL or TIME. Optuna selected stop_pct=2.5 because trial 5 was the first to hit that Sharpe.

### Out-of-Sample (OS)
- Period: data rows 2024-01-02 to 2025-12-31 (491 rows); simulation starts 2024-01-15 (after SMA warmup)
- Parameters: same as IS (fast_window=6, stop_pct=2.5)

| Metric | Value |
|---|---|
| Trades (round-trips) | 43 |
| Sharpe Ratio (annualized) | −0.8230 |
| Sortino Ratio (annualized) | −1.0993 |
| Maximum Drawdown | −6.84% |
| HPR | +2.38% |
| Monthly Return | +0.11% |
| Annual Return | +1.24% |

OS exit reasons: 33 SIGNAL, 10 TIME, **0 STOP-LOSS**

---

## 7. Key Non-Obvious Facts

1. **Stop-loss never triggered** in either IS or OS. All 46 IS trades and 43 OS trades were exited by an opposite SMA crossover (SIGNAL) or the 15-session time limit (TIME). stop_pct is part of the defined strategy but had zero effect on all backtested results.

2. **Sharpe is negative but HPR is positive.** IS: Sharpe=−0.21, HPR=+9.50%. This is not a contradiction. It means average daily returns are slightly positive (hence positive HPR) but daily return volatility is high. After subtracting the 0.023%/day risk-free rate, the mean excess return is near zero, so dividing by high std gives a small negative Sharpe.

3. **stop_pct has no discriminating power on IS.** The optimizer effectively only selected on fast_window. stop_pct=2.5 was chosen by Optuna simply because trial #5 was the first to reach Sharpe=−0.2124 with fast_window=6.

4. **VN30F1M close prices in 2022:** first=1558.5 (2022-01-04), last=1004.5 (2022-12-30). YTD decline: −35.5%. This bear market made SHORT positions profitable (momentum strategy benefited from following the downtrend).

5. **Simulation starts 9 days after data starts** because SMA(10) requires 10 rows; the first 9 rows have NaN for sma_slow and are dropped by `compute_indicators()`.

6. **OS CSV starts 2024-01-02** (not 2024-01-01 as in config) because 2024-01-01 is New Year's Day — the DB has no trading data for it.

---

## 8. Database

- **Server:** PostgreSQL 13.5 at api.algotrade.vn:5432
- **Database:** algotradeDB
- **User:** cs408_2026
- **Credentials:** stored in `D:\APCS\Computational Finance\ProtoMarketMaker\.env` (never committed)

### Two tables used

**`quote.close`** — daily closing price
```
datetime     DATE        NOT NULL
tickersymbol VARCHAR(11) NOT NULL
price        NUMERIC
```
6.4M total rows; 5,136 for VN30F* futures.

**`quote.futurecontractcode`** — maps abstract code to real ticker per day
```
tickersymbol VARCHAR(11) NOT NULL
datetime     DATE        NOT NULL
futurecode   VARCHAR(11) NOT NULL
```
8,757 total rows; 2,233 for VN30F1M.

### The SQL query (from `database/query.py`)
```sql
SELECT c.datetime, c.tickersymbol, c.price
FROM quote.close c
JOIN quote.futurecontractcode fc
  ON c.datetime = fc.datetime AND fc.tickersymbol = c.tickersymbol
WHERE fc.futurecode = %s
  AND c.datetime BETWEEN %s AND %s
ORDER BY c.datetime
```
The JOIN filters to only the front-month contract (VN30F1M) for each date, handling monthly contract rollovers automatically (e.g., VN30F2201 → VN30F2202 on 2022-01-21).

---

## 9. config.py: How Variables Are Loaded

```python
# _root = my_result2/  (two dirname() calls up from config/config.py)
load_dotenv(os.path.join(_root, "..", ".env"))   # reads ProtoMarketMaker/.env

CONFIG            # from parameter/config.json         → IS/OS dates, fee, contract
OPTIMIZATION_CONFIG  # from parameter/optimization_parameter.json → ranges, seed, trials
BEST_CONFIG       # from parameter/optimized_parameter.json     → fast_window=6, stop_pct=2.5
db_params         # dict: host, port, database, user, password from .env
```

---

## 10. How Each Script Works

### `data_loader.py`
- Reads CONFIG for date ranges and contract
- Opens DataService (connects to DB)
- Calls `get_close_price()` twice (IS and OS)
- Saves CSVs to `data/is/` and `data/os/`

### `backtesting.py`
- `process_data(evaluation=False/True)` → loads IS or OS CSV, cleans it
- `compute_indicators(df, fast_window)` → adds sma_fast, sma_slow, cross_up, cross_down; drops NaN warmup rows
- `run(data, fast_window, stop_pct)` → day-by-day simulation loop
- `plot_hpr/drawdown/position()` → saves SVGs to result/backtest/
- `__main__` reads BEST_CONFIG and runs IS backtest

### `optimization.py`
- Loads IS data once (shared across all trials)
- Optuna objective: suggest fast_window (int) + stop_pct (float, step=0.1) → run backtester → return IS Sharpe (or −99 if < 30 trades)
- OptunaCallback: logs every trial to `result/optimization/optimization_log.csv`
- After 100 trials: saves best params to `parameter/optimized_parameter.json`

### `evaluation.py`
- Reads BEST_CONFIG (fast_window=6, stop_pct=2.5)
- Calls `process_data(evaluation=True)` → loads OS CSV
- Runs backtester with those params
- Prints metrics, saves charts to `result/optimization/`

---

## 11. Metric Formulas (exact implementations)

```python
# HPR: compound all daily returns
hpr = np.cumprod(1 + np.array(daily_returns))[-1] - 1

# Sharpe (then multiply by sqrt(250) to annualize)
excess = [r - 0.00023 for r in daily_returns]
sharpe_daily = mean(excess) / std(daily_returns, ddof=1)
sharpe_annual = sharpe_daily * sqrt(250)

# Sortino (then multiply by sqrt(250) to annualize)
downside = [min(0, r - 0.00023) for r in daily_returns]
downside_risk = sqrt(mean(d**2 for d in downside))
sortino_daily = (mean(daily_returns) - 0.00023) / downside_risk
sortino_annual = sortino_daily * sqrt(250)

# MDD: running peak-to-trough
peak = 1.0; cur = 1.0; mdd = 0.0
for r in daily_returns:
    cur *= (1 + r)
    peak = max(peak, cur)
    dd = cur/peak - 1
    mdd = min(mdd, dd)

# Monthly return: arithmetic mean of month-end pct_change
monthly_return = mean(monthly_asset_series.pct_change().dropna())

# Annual return: geometric mean annualized
annual_return = prod(1 + monthly_returns) ** (12/n_months) - 1
```

---

## 12. Known Coding Gotchas

| Gotcha | Detail |
|---|---|
| `matplotlib.use("Agg")` | Must appear before `import matplotlib.pyplot`. Without it: crashes on Windows with no display. |
| ASCII-only in `print()` | Windows cp1252 encoding crashes on non-ASCII characters (Vietnamese, arrows, emoji). |
| `Decimal` for money | `float` has rounding errors. All capital and fee calculations use `from decimal import Decimal`. Convert prices with `Decimal(str(float_val))`. |
| Exit before entry | Simulation checks exits first, then entries, each day. Prevents holding two positions simultaneously. |
| `reset_index(drop=True)` | Called after `dropna()` in `compute_indicators()`. Without it, index has gaps → bugs in `.iloc` access. |
| `.shift(1)` = yesterday | In crossover detection: `sma_fast.shift(1)` = yesterday's fast SMA. Do not confuse with `.shift(-1)` = tomorrow. |
| `stop_pct` step=0.1 | `trial.suggest_float("stop_pct", 0.5, 3.0, step=0.1)` — discrete steps. |
| `evaluation=True` | Pass to `process_data()` to use OS CSV; default `False` uses IS CSV. |

---

## 13. Documents Available

| File | What it covers |
|---|---|
| `GUIDE.md` | Step-by-step beginner teaching doc: purpose/input/output/knowledge/gotchas per step |
| `docs/charts_and_metrics.md` | Deep explanation of every metric formula and every chart |
| `docs/DATABASE_GUIDE.md` | DB schema, sample rows, SQL query explained line by line, init.sql |
| `README.md` | Compact PLUTUS report (for submission) |
| `README2.md` | Detailed PLUTUS report with Discussion sections and Conclusion |

---

## 14. Running Order

```bash
cd "D:/APCS/Computational Finance/ProtoMarketMaker/my_result2"
source ../venv/Scripts/activate

python data_loader.py     # Step 2: download IS + OS CSVs from DB
python backtesting.py     # Step 4: IS backtest with current optimized_parameter.json
python optimization.py    # Step 5: search fast_window + stop_pct, overwrites optimized_parameter.json
python backtesting.py     # Step 4: re-run IS backtest with newly optimized params
python evaluation.py      # Step 6: OS backtest using optimized_parameter.json
```

---

## 15. Installed Packages (requirements.txt)

```
pandas==3.0.1
psycopg2-binary==2.9.11
python-dotenv==1.2.2
matplotlib==3.10.8
numpy==2.4.2
optuna==4.7.0
```

Install: `pip install -r ../requirements.txt`
(requirements.txt lives at the ProtoMarketMaker root, one level up from my_result2/)
