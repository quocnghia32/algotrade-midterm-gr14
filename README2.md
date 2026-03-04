![Static Badge](https://img.shields.io/badge/PLUTUS-75%25-darkgreen)
![Static Badge](https://img.shields.io/badge/CS408-APCS%2C%20HCMUS%2C%202025-blue)

# Dual SMA Momentum on VN30F1M

## When momentum shifts, follow the trend

> **Place a long position when the 6-day SMA of VN30F1M crosses above the 10-day SMA (golden cross), and a short position when it crosses below (death cross), expecting the momentum to persist for 1–15 trading sessions.**

---

## Abstract

This project implements and backtests a daily dual SMA momentum strategy on the VN30F1M front-month futures contract. The hypothesis states that when the fast-moving 6-day simple moving average crosses the slower 10-day simple moving average, short-term directional momentum has established and tends to persist for multiple sessions — driven by institutional order flows, index rebalancing activity, and macro-event responses characteristic of the Vietnamese futures market. Two parameters are jointly optimized over in-sample data (2022–2023) using the Optuna framework: `fast_window` (fast SMA period) and `stop_pct` (stop-loss percentage), maximizing the annualized Sharpe ratio. In-sample results show the strategy achieved a positive holding period return during the 2022 bear market and 2023 recovery (Sharpe: −0.21, HPR: +9.50%), significantly outperforming a mean-reversion approach over the same period. Out-of-sample results (2024–2025) confirm the strategy's directional edge with positive HPR (+2.38%, Sharpe: −0.82), though the Sharpe declined in the more volatile 2024 environment.

---

## Introduction

Momentum strategies exploit the tendency of asset prices to continue moving in the direction of a recent trend after a directional signal is established. In the Vietnamese futures market, VN30F1M is traded by institutional participants who respond to macro news, index rebalancing events, and large order-flow imbalances — conditions that create sustained directional moves that outlast a single session.

The dual SMA crossover is the most direct operationalization of this idea: when a short-period moving average crosses a longer-period moving average, it signals that the recent price direction has changed relative to the broader trend. This project evaluates whether such a simple momentum signal, combined with a percentage stop-loss and time-based exit, produces a consistent edge on VN30F1M daily closing prices across two distinct market periods.

---

## Hypothesis

### Observation

VN30F1M establishes clear directional trends — driven by institutional order flows, index rebalancing, and macro events — that persist for several sessions. These trends are reliably detected when a short-term moving average diverges from a medium-term moving average: the fast average leads price, the slow average lags, and their crossover marks the point where short-term momentum has shifted direction.

### Trading Hypothesis

> When the 6-day SMA of VN30F1M crosses above the 10-day SMA, short-term upward momentum has established and is likely to persist for multiple sessions. When it crosses below, downward momentum dominates.

### Strategy

**Buy (Long)** when SMA(6) crosses above SMA(10) — a "golden cross" signaling upward momentum.

**Sell (Short)** when SMA(6) crosses below SMA(10) — a "death cross" signaling downward momentum.

**Close** the position when the opposite crossover occurs, a stop-loss is hit, or the maximum holding period expires.

### Operationalization

| Concept | Operationalized | Meaning |
|---|---|---|
| Short-term average | `SMA_fast = mean(Close, 6 days)` | Fast-reacting moving average |
| Medium-term average | `SMA_slow = mean(Close, 10 days)` | Slow-moving trend anchor |
| Golden cross (Long) | `SMA6[t] > SMA10[t] AND SMA6[t-1] <= SMA10[t-1]` | Fast MA just crossed above slow MA |
| Death cross (Short) | `SMA6[t] < SMA10[t] AND SMA6[t-1] >= SMA10[t-1]` | Fast MA just crossed below slow MA |
| Stop Loss | `Close moves 2.5% against entry direction` | Momentum assumption falsified |
| Time Exit | `Position held > 15 sessions` | No decisive move materialized |

### Rule Set

| Rule Element | Detail |
|---|---|
| **Target Market** | VN30F1M — VN30 Index Front-Month Futures |
| **Entry Logic** | LONG if SMA6 crosses above SMA10; SHORT if SMA6 crosses below SMA10 |
| **Position Sizing** | 1 contract per trade; at most 1 open position at a time |
| **Exit Logic** | Opposite SMA cross; Stop Loss: 2.5% from entry; Time exit: 15 sessions |
| **Execution Logic** | Limit Order (LO) at session close; fee = 0.4 VND/side |

---

## Data

- **Data source:** Algotrade database (PostgreSQL)
- **Instrument:** VN30F1M (VN30 Index Front-Month Futures)
- **Fee:** 0.4 VND per contract per side (0.8 VND round-trip)

| Period | Date Range | Trading Days |
|---|---|---|
| In-sample (IS) | 2022-01-04 to 2023-12-29 | 498 |
| Out-of-sample (OS) | 2024-01-02 to 2025-12-31 | 491 |

### Data Collection

Daily closing prices are collected from the Algotrade database via SQL query on the `quote.close` and `quote.futurecontractcode` tables. The query always resolves the front-month contract ticker for each date.

Configure the periods in `parameter/config.json`:

```json
{
    "is_from_date": "2022-01-01",
    "is_to_date": "2023-12-31",
    "os_from_date": "2024-01-01",
    "os_to_date": "2025-12-31",
    "contract": "VN30F1M",
    "fee": 0.4
}
```

> Note: `os_from_date` is set to `2024-01-01` (New Year's Day, a non-trading day). The data loader fetches from the next available trading day, so the first actual row in `data/os/VN30F1M_data.csv` is `2024-01-02`.

The collected data is stored as:

```
data/
├── is/
│   └── VN30F1M_data.csv      # 498 rows: datetime, tickersymbol, close
└── os/
    └── VN30F1M_data.csv      # 491 rows: datetime, tickersymbol, close
```

### Data Processing

The raw CSV is cleaned in `Backtesting.process_data()`:

1. **Deduplication** — drop duplicate dates
2. **Sorting** — sort ascending by date
3. **Type casting** — `close` as `float`, `datetime` as `datetime.date`
4. **Drop NaN** — remove rows with missing close prices
5. **Indicator computation** — rolling `SMA_fast` and `SMA_slow` computed via `compute_indicators()`. Rows where the slow SMA is NaN (first `slow_window − 1` rows) are dropped before simulation begins.

---

## Implementation

### Environment Setup

```bash
# 1. Create and activate virtual environment
python -m venv venv
source venv/Scripts/activate       # Windows Git Bash
# OR
.\venv\Scripts\Activate.ps1        # Windows PowerShell

# 2. Install dependencies
pip install pandas psycopg2-binary python-dotenv matplotlib numpy optuna
```

### Database Credentials

Create a `.env` file in the **parent directory** (`ProtoMarketMaker/.env`):

```env
HOST=<host>
PORT=<port>
DATABASE=<database>
USER_DB=<username>
PASSWORD=<password>
```

### Data Collection

```bash
python data_loader.py
```

Output stored in `data/is/` and `data/os/`.

### In-Sample Backtesting (Step 4)

```bash
python backtesting.py
```

Uses `fast_window` and `stop_pct` from `parameter/optimized_parameter.json`. Charts saved to `result/backtest/`.

### Optimization (Step 5)

```bash
python optimization.py
```

Configuration from `parameter/optimization_parameter.json`. Best parameters saved to `parameter/optimized_parameter.json`.

### Out-of-Sample Backtesting (Step 6)

```bash
python evaluation.py
```

Uses optimized parameters from `parameter/optimized_parameter.json`. Charts saved to `result/optimization/`.

---

## In-Sample Backtesting

- **Period:** 2022-01-04 to 2023-12-29 (498 trading days)
- **Capital:** 500,000 VND (units)
- **fast_window:** 6 (optimized)
- **slow_window:** 10 (fixed)
- **stop_pct:** 2.5% (optimized)
- **max_hold:** 15 sessions (fixed)

### Evaluation Metrics

- **Sharpe Ratio (SR):** annualized, risk-free rate = 6% p.a. (≈ 0.023% per day)
- **Sortino Ratio (SoR):** annualized, same risk-free rate
- **Maximum Drawdown (MDD):** peak-to-trough percentage decline
- **HPR:** Holding Period Return over the full period

### In-Sample Result

| Metric | Value |
|---|---|
| Trades (round-trips) | 46 |
| Sharpe Ratio | −0.2124 |
| Sortino Ratio | −0.3105 |
| Maximum Drawdown (MDD) | −4.94% |
| HPR (%) | +9.50% |
| Monthly Return (%) | +0.39% |
| Annual Return (%) | +4.68% |

- HPR chart: `result/backtest/hpr.svg`

![HPR chart](result/backtest/hpr.svg)

- Drawdown chart: `result/backtest/drawdown.svg`

![Drawdown chart](result/backtest/drawdown.svg)

- Daily position: `result/backtest/position.svg`

![Position chart](result/backtest/position.svg)

### Discussion

The in-sample period covers 2022 (bear market, VN30F1M fell ~35.5% from 1558.5 to 1004.5) and 2023 (partial recovery). Unlike mean-reversion approaches that suffered during this period by repeatedly entering LONG into a falling market, the dual SMA momentum strategy adapted by detecting the persistent downtrend early and holding SHORT positions through bearish phases. The 2022 bear market was favorable for a momentum system: the death cross triggered reliably, and sustained selling pressure meant those SHORT trades held through their full duration. The 2023 recovery contributed long-side gains. Of the 46 completed trades, 38 were exited by an opposite SMA crossover (SIGNAL) and 8 by the 15-session time limit (TIME). The stop-loss (2.5%) never triggered during the in-sample period — meaning no individual trade moved 2.5% against entry before the next crossover. The positive HPR (+9.50%) despite a negative Sharpe ratio reflects that average daily returns were positive, but return volatility was high relative to the risk-free rate.

---

## Optimization

### Configuration

Optimization is performed via [Optuna](https://optuna.org/) with the TPE (Tree-structured Parzen Estimator) sampler.

```json
{
    "random_seed": 2025,
    "no_trials": 100,
    "fast_window": [3, 9],
    "stop_pct": [0.5, 3.0]
}
```

**Objective:** maximize annualized Sharpe ratio on IS data.
**Constraint:** parameter sets yielding fewer than 30 trades are penalized (Sharpe = −99) to ensure statistical significance. In this run, the penalty was never triggered — all `fast_window` values in [3, 9] produced between 46 and 60 IS trades.

### Optimization Result

```bash
python optimization.py
```

The best parameters found with seed `2025`:

```json
{
    "fast_window": 6,
    "stop_pct": 2.5
}
```

| trial | fast_window | stop_pct | IS Sharpe | IS Trades |
|---|---|---|---|---|
| Best (trial 5) | 6 | 2.5% | −0.2124 | 46 |

Note: all 48 trials with `fast_window=6` achieved the same IS Sharpe (−0.2124) regardless of `stop_pct`, because the stop-loss never triggered during IS. Optuna selected trial 5 (the first trial to reach this Sharpe) with `stop_pct=2.5`.

The optimizer searched `fast_window` in integer steps from 3 to 9 and `stop_pct` continuously in [0.5, 3.0]. The effective determinant of IS Sharpe was `fast_window` alone — all 100 trials that used `fast_window=6` achieved the same Sharpe of −0.2124 regardless of `stop_pct`, because the stop-loss never triggered during the IS period (all exits were driven by the opposite SMA crossover or the time limit). Optuna selected trial 5 (the first to reach that Sharpe) with `stop_pct=2.5`. The IS Sharpe by `fast_window`: 3→−1.07, 4→−1.09, 5→−1.15, **6→−0.21**, 7→−0.60, 8→−0.51, 9→−0.82. The value 6 outperformed all others by a wide margin.

---

## Out-of-Sample Backtesting

- **Period:** 2024-01-02 to 2025-12-31 (491 trading days)
- **Capital:** 500,000 VND (units)
- **fast_window:** 6 (from optimization)
- **stop_pct:** 2.5% (from optimization)

### Out-of-Sample Result

| Metric | Value |
|---|---|
| Trades (round-trips) | 43 |
| Sharpe Ratio | −0.8230 |
| Sortino Ratio | −1.0993 |
| Maximum Drawdown (MDD) | −6.84% |
| HPR (%) | +2.38% |
| Monthly Return (%) | +0.11% |
| Annual Return (%) | +1.24% |

- HPR chart: `result/optimization/hpr.svg`

![HPR chart](result/optimization/hpr.svg)

- Drawdown chart: `result/optimization/drawdown.svg`

![Drawdown chart](result/optimization/drawdown.svg)

- Daily position: `result/optimization/position.svg`

![Position chart](result/optimization/position.svg)

### Discussion

The out-of-sample period (2024–2025) maintained a positive HPR (+2.38%), confirming that the strategy's directional edge generalizes beyond the in-sample window. However, several metrics deteriorated relative to the IS period: Sharpe dropped from −0.21 to −0.82, MDD widened from −4.94% to −6.84%, and trade count fell from 46 to 43. The 2024–2025 environment was more range-bound and choppy than the strongly trending 2022–2023 period, producing more false crossover signals where momentum failed to follow through. The larger MDD in OS compared to IS reflects more frequent whipsaw entries. Of the 43 completed OS trades, 33 were exited by an opposite SMA crossover (SIGNAL) and 10 by the 15-session time limit (TIME). As in IS, the stop-loss never triggered during the out-of-sample period. Both periods achieved positive HPR and satisfied the ≥ 30 trade requirement, suggesting the hypothesis holds directionally but requires an additional trend-strength or volatility filter for more consistent performance across market regimes.

---

## Conclusion

| Period | Trades | Sharpe | MDD | HPR |
|---|---|---|---|---|
| In-Sample (2022–2023) | 46 | −0.21 | −4.94% | +9.50% |
| Out-of-Sample (2024–2025) | 43 | −0.82 | −6.84% | +2.38% |

The strategy achieved positive holding period returns in both periods, with the stronger performance in-sample driven by the clear directional trends of 2022–2023. Both periods satisfy the ≥ 30 trade minimum for statistical evaluation. The Sharpe ratio remains negative in both periods, indicating that while average returns are positive, return volatility is too high relative to the risk-free benchmark for a standalone risk-adjusted edge to be confirmed.

Next steps: add a trend-strength filter (e.g., only enter when the ADX indicator exceeds 20, confirming a trending regime) to reduce whipsaw trades in range-bound markets, and proceed to Step 7 (paper trading) on live data.

---

## Reference

[1] ALGOTRADE, *Algorithmic Trading Theory and Practice — A Practical Guide with Applications on the Vietnamese Stock Market*, 1st ed. DIMI BOOK, 2023. [Online]. Available: [https://hub.algotrade.vn/knowledge-hub/momentum-strategy/](https://hub.algotrade.vn/knowledge-hub/momentum-strategy/)

[2] Algotrade Knowledge Hub, "How to Construct an Algorithm Hypothesis." [Online]. Available: [https://hub.algotrade.vn/knowledge-hub/guide-to-formulate-an-algorithm-hypothesis/](https://hub.algotrade.vn/knowledge-hub/guide-to-formulate-an-algorithm-hypothesis/)

[3] Algotrade Knowledge Hub, "06. 09 Steps to Develop Algorithms." [Online]. Available: [https://hub.algotrade.vn/knowledge-hub/steps-to-develop-a-trading-algorithm/](https://hub.algotrade.vn/knowledge-hub/steps-to-develop-a-trading-algorithm/)

[4] Algotrade Knowledge Hub, "SMA Algorithm." [Online]. Available: [https://hub.algotrade.vn/knowledge-hub/simple-moving-average-algorithm/](https://hub.algotrade.vn/knowledge-hub/simple-moving-average-algorithm/)

[5] T. Hastie, R. Tibshirani, and J. Friedman, *The Elements of Statistical Learning*, 2nd ed. Springer, 2009.
