# Charts and Metrics Explained
### Everything produced by `backtesting.py` and `evaluation.py` in my_result2

---

## Overview

After running the strategy simulation, we produce **7 metrics** and **3 charts**. The same set is produced twice — once for the In-Sample period (IS, 2022–2023) and once for the Out-of-Sample period (OS, 2024–2025).

| Output type | IS location | OS location |
|---|---|---|
| Metrics | printed to console | printed to console |
| HPR chart | `result/backtest/hpr.svg` | `result/optimization/hpr.svg` |
| Drawdown chart | `result/backtest/drawdown.svg` | `result/optimization/drawdown.svg` |
| Position chart | `result/backtest/position.svg` | `result/optimization/position.svg` |

---

# Part 1 — Metrics

## What is a "metric"?

A **metric** is a single number that summarises one aspect of how the strategy performed. No single metric tells the full story — you need all of them together to judge whether a strategy is good.

---

## Metric 1 — Trades (Round-Trips)

### What it measures
How many **complete** trades the strategy made (one full buy + sell cycle, or short + cover cycle).

### Definition
A **round-trip** = one entry + one exit:
- ENTRY_LONG + EXIT_LONG = 1 trade
- ENTRY_SHORT + EXIT_SHORT = 1 trade

### How it is computed
```python
def trade_count(self) -> int:
    return sum(1 for t in self.transactions if t["side"].startswith("EXIT"))
```
We count exit events (each exit closes one round-trip).

### Our results
| Period | Trades |
|---|---|
| IS (2022–2023) | 46 |
| OS (2024–2025) | 43 |

### Why it matters
- Too few trades (< 30) → results may be due to luck, not a real edge
- The minimum of 30 trades is enforced during optimization

### How to read it
- 46 trades over ~498 trading days ≈ roughly one trade every 11 days
- Not a high-frequency strategy — it waits for clear SMA crossover signals

---

## Metric 2 — HPR (Holding Period Return)

### What it measures
The **total percentage gain or loss** of the portfolio from start to end of the period.

### Definition
```
HPR = (final capital / initial capital) − 1
```

### How it is computed
```python
def hpr(self) -> float:
    return float((np.cumprod(1 + np.array(self.period_returns)) - 1)[-1])
```
- `self.period_returns` is the list of daily returns: `[r₁, r₂, ..., rₙ]`
- `np.cumprod(1 + returns)` compounds them day by day
- `[-1]` takes the final value (end of period)
- Subtract 1 to get a percentage gain/loss

**Example:**
```
Day 1 return: +0.5%   →  1.005
Day 2 return: −0.2%   →  1.005 × 0.998 = 1.002990
Day 3 return: +1.0%   →  1.002990 × 1.010 = 1.013020
HPR = 1.013020 − 1 = +1.30%
```

### Our results
| Period | HPR |
|---|---|
| IS (2022–2023) | **+9.50%** |
| OS (2024–2025) | **+2.38%** |

### How to read it
- **Positive** = strategy made money overall
- **Negative** = strategy lost money overall
- HPR = +9.50% means: starting with 500,000 VND → ending with 547,500 VND
- Note: HPR can be positive even when Sharpe is negative (which is our case). This happens when the average return is positive but highly volatile day-to-day.

---

## Metric 3 — Monthly Return

### What it measures
The **average return per calendar month**, expressed as a percentage.

### How it is computed
```python
monthly_df["monthly_return"] = monthly_df["asset"].pct_change()
return monthly_df["monthly_return"].mean()
```
1. Sample portfolio value at the **last trading day of each month**
2. Compute percentage change from month to month: `(this_month − last_month) / last_month`
3. Take the **arithmetic mean** of all monthly returns

**Example:**
```
Jan end: 502,000   Feb end: 498,000   Mar end: 510,000

Jan→Feb:  (498,000 − 502,000) / 502,000 = −0.80%
Feb→Mar:  (510,000 − 498,000) / 498,000 = +2.41%

Average monthly return = (−0.80% + 2.41%) / 2 = +0.80%
```

### Our results
| Period | Monthly Return |
|---|---|
| IS (2022–2023) | +0.39% |
| OS (2024–2025) | +0.11% |

### How to read it
- +0.39%/month sounds small, but compounds to ~4.7% annually
- A monthly return of +0% means the strategy roughly broke even on average each month

---

## Metric 4 — Annual Return

### What it measures
The **annualized return** — what the monthly return compounds to over a full year.

### How it is computed
```python
annual_return = (
    np.prod(1 + monthly_returns) ** (12 / len(monthly_returns))
    - 1
)
```
This is the **geometric mean** compounded to 12 months:

```
Step 1: Compound all observed monthly returns together:
        Product = (1 + r₁) × (1 + r₂) × ... × (1 + rₙ)

Step 2: Raise to the power of (12 / n) to normalize to 12 months:
        Annual = Product^(12/n) − 1
```

**Why geometric mean, not simple multiplication of monthly return × 12?**
Because compounding is multiplicative, not additive. A +10% month followed by a −10% month does not give 0%:
```
(1.10) × (0.90) = 0.99 → actually −1%, not 0%
```

### Our results
| Period | Annual Return |
|---|---|
| IS (2022–2023) | +4.68% |
| OS (2024–2025) | +1.24% |

### How to read it
- +4.68%/year is a modest positive return — better than leaving money idle, but below typical market benchmarks (~8–12%/year for equities)
- A bank deposit in Vietnam earns roughly 5–7%/year, so the IS annual return is roughly in that range

---

## Metric 5 — Sharpe Ratio

### What it measures
**Return per unit of total risk** — it answers: "How much did I earn *above the risk-free rate*, relative to how volatile my daily returns were?"

### Definition
```
Sharpe Ratio = Mean(daily excess returns) / StdDev(daily returns)  ×  √250
```

Where:
- **Excess return** = daily return − risk-free daily rate
- **Risk-free rate** = 6% per year ÷ 250 trading days ≈ 0.023% per day (Vietnamese bank deposit benchmark)
- **√250** = annualizes the ratio (250 trading days per year)

### How it is computed
```python
def sharpe_ratio(self, risk_free_return: float) -> float:
    excess = [r - risk_free_return for r in self.period_returns]
    return float(np.mean(excess) / np.std(self.period_returns, ddof=1))

# In backtesting.py main:
sharpe = bt.metric.sharpe_ratio(float(RISK_FREE_DAILY)) * np.sqrt(250)
# RISK_FREE_DAILY = 0.00023  (0.023% per day)
```

**Numerical example:**
```
Suppose daily returns over 5 days: [+0.5%, −0.3%, +0.8%, −0.1%, +0.4%]
Risk-free daily rate: 0.023%

Excess returns: [+0.477%, −0.323%, +0.777%, −0.123%, +0.377%]
Mean excess: +0.237%
StdDev of returns: 0.415%

Daily Sharpe = 0.237 / 0.415 = 0.571
Annualized Sharpe = 0.571 × √250 = 9.03  ← very high (this is just an example)
```

### Our results
| Period | Sharpe Ratio |
|---|---|
| IS (2022–2023) | −0.2124 |
| OS (2024–2025) | −0.8230 |

### Interpretation guide

| Sharpe value | Meaning |
|---|---|
| > 2.0 | Excellent — professional hedge fund territory |
| 1.0 – 2.0 | Good — solid risk-adjusted return |
| 0.0 – 1.0 | Acceptable — positive but modest edge |
| < 0.0 | Below risk-free rate — strategy returned less than a bank deposit on a risk-adjusted basis |
| −99 | Penalty value used in optimization for < 30 trades |

### Why our Sharpe is negative even though HPR is positive
The HPR is +9.50% (IS), but the Sharpe is −0.21. This seems contradictory but is not:
- Our average daily return is **slightly positive** (that's why HPR > 0)
- But the **volatility** of those daily returns is **very high** — some days gain a lot, some days lose a lot
- The risk-free rate benchmark is 0.023%/day
- After subtracting the risk-free rate, the average excess return is tiny or slightly negative
- Dividing by high volatility → negative Sharpe

In other words: yes the strategy made money, but it was very bumpy — a bank deposit would have given a smoother ride for nearly the same return.

---

## Metric 6 — Sortino Ratio

### What it measures
Like Sharpe, but **only penalises losing days**. It ignores upside volatility (big winning days).

The argument: large winning days are not "risk" — they are desirable. Why penalise a strategy for having great days? Sortino separates good volatility (upside) from bad volatility (downside).

### Definition
```
Sortino Ratio = (Mean daily return − Risk-free rate) / Downside Deviation  ×  √250
```

Where **Downside Deviation** only counts days when the return was below the risk-free rate:
```
Downside = [min(0, r − risk_free) for each day]
Downside Deviation = √(mean(downside²))
```

### How it is computed
```python
def sortino_ratio(self, risk_free_return: float) -> float:
    downside = [min(0.0, r - risk_free_return) for r in self.period_returns]
    downside_risk = float(np.sqrt(np.mean([d ** 2 for d in downside])))
    return float((np.mean(self.period_returns) - risk_free_return) / downside_risk)

# Annualized:
sortino = bt.metric.sortino_ratio(float(RISK_FREE_DAILY)) * np.sqrt(250)
```

**Key difference from Sharpe:**
- A day with return +5% → Sharpe penalises this (high variance). Sortino does **not** (no downside).
- A day with return −2% → Both Sharpe and Sortino penalise this.

### Our results
| Period | Sortino Ratio |
|---|---|
| IS (2022–2023) | −0.3105 |
| OS (2024–2025) | −1.0993 |

### How to read it
- Sortino is always ≥ Sharpe (or equal), because the denominator is smaller or equal
- Our IS Sortino (−0.31) is worse than IS Sharpe (−0.21) — unusual. This means downside days are frequent and the strategy has more bad days than good days, even though it ends profitable. This is consistent with a momentum strategy: many small losses, fewer large wins.
- A Sortino > 1.0 is generally considered good

---

## Metric 7 — Maximum Drawdown (MDD)

### What it measures
The **worst loss from a peak to a subsequent trough** during the period. It answers: "What is the largest consecutive loss I would have suffered?"

### Definition
```
At each point in time:
  Drawdown(t) = (current portfolio value / highest ever value) − 1

MDD = minimum value of Drawdown(t) over the whole period
```

MDD is always ≤ 0 (a drawdown is always a loss from peak).

### How it is computed
```python
def maximum_drawdown(self):
    peak = 1.0
    cur = 1.0
    mdd = 0.0
    dds = []                        # daily drawdown series (used for the chart)
    for r in self.period_returns:
        cur *= 1 + r                # compound daily return
        peak = max(peak, cur)       # update running peak
        dd = cur / peak - 1         # drawdown from current peak
        dds.append(dd)
        mdd = min(mdd, dd)          # track worst (most negative) drawdown
    return mdd, dds
```

**Numerical example:**
```
Day 1: +2%  →  cur=1.020  peak=1.020  dd= 0.0%
Day 2: +3%  →  cur=1.051  peak=1.051  dd= 0.0%
Day 3: −5%  →  cur=0.998  peak=1.051  dd=−5.0%    ← drawdown starts
Day 4: −2%  →  cur=0.978  peak=1.051  dd=−6.9%    ← gets worse
Day 5: +4%  →  cur=1.017  peak=1.051  dd=−3.2%    ← recovering
Day 6: +4%  →  cur=1.058  peak=1.058  dd= 0.0%    ← new peak, drawdown over

MDD = −6.9%  (worst point was Day 4)
```

### Our results
| Period | MDD |
|---|---|
| IS (2022–2023) | −4.94% |
| OS (2024–2025) | −6.84% |

### How to read it
- MDD = −4.94% means: at the worst point, the portfolio had lost 4.94% from its peak
- In absolute terms: peak was ~522,000 VND → fell to ~496,200 VND before recovering
- **Lower (less negative) is better**
- The OS MDD (−6.84%) is worse than IS (−4.94%), suggesting more whipsaw trades in 2024–2025
- For context, a buy-and-hold VN30F position in 2022 had a peak-to-trough decline of ~42%

---

# Part 2 — Charts

## Chart 1 — HPR Chart (`hpr.svg`)

### What it shows
The **cumulative portfolio growth over time** as a percentage change from the starting capital.

### How it is computed
```python
def plot_hpr(self, path):
    assets = pd.Series([float(a) for a in self.daily_assets])
    hpr = ((assets / assets.iloc[0]) - 1) * 100
    plt.plot(self.tracking_dates, hpr.values[1:], ...)
```
- `self.daily_assets` = the portfolio's total value at end of each day (starts at 500,000)
- `assets / assets.iloc[0]` = normalize to 1.0 at the start
- Subtract 1, multiply by 100 → percentage gain/loss from day 0

### Axes
- **X-axis (horizontal):** Date (trading day), running left to right chronologically
- **Y-axis (vertical):** HPR in %, relative to initial capital of 500,000 VND
  - 0% = no change
  - +5% = portfolio is at 525,000 VND
  - −3% = portfolio is at 485,000 VND

### How to read it

```
+10% ─────────────────────────────── ╮  ← peak
                                     │
 +5% ─────────────────────╮         │
                           │         ╰──
  0% ─────────────────     │
                      ╰────╯
                      ↑ dip (loss period)
```

- **Rising line** = strategy is making money during that period
- **Falling line** = strategy is losing money during that period
- **Flat line** = no open position (inventory = 0), no gains or losses
- The **final point** on the right = the HPR value reported in the metrics table

### What to look for
| Pattern | Meaning |
|---|---|
| Steady upward slope | Consistent profits, low volatility |
| Sharp drop then recovery | A losing streak, then recovery |
| Long flat sections | No signals firing (market in transition) |
| Overall positive end | Strategy made money |
| Overall negative end | Strategy lost money |

### Our IS result
The line starts at 0% on 2022-01-17 (first simulation day) and ends at approximately +9.50% on 2023-12-29, with significant ups and downs reflecting both the 2022 bear market (strategy benefited from SHORT positions) and 2023 recovery (LONG positions).

---

## Chart 2 — Drawdown Chart (`drawdown.svg`)

### What it shows
How far the portfolio is **below its previous all-time high** on each day. This visualises losing streaks.

### How it is computed
```python
def plot_drawdown(self, path):
    _, dds = self.metric.maximum_drawdown()   # dds = daily drawdown series
    plt.plot(self.tracking_dates, dds, color="black", label="Drawdown")
    plt.fill_between(self.tracking_dates, dds, 0, alpha=0.2, color="red")
```
- `dds` is the list of daily drawdown values (all ≤ 0) computed in `maximum_drawdown()`
- `fill_between(dates, dds, 0, color="red")` fills the area between the line and 0 with red — making drawdown periods visually obvious

### Axes
- **X-axis:** Date
- **Y-axis:** Drawdown (always ≤ 0)
  - 0.00 = at or above all-time high (no drawdown)
  - −0.05 = 5% below the all-time high
  - −0.10 = 10% below the all-time high

### How to read it

```
 0.00 ──────┬──────────────────────────────────  ← reference line (at peak = no loss)
            │                 ↑ recovered to peak
−0.02 ──────┤      ╭──────────╯
            │ ╭────╯
−0.05 ──────┤─╯
            ↑
         MDD point (worst drawdown)
```

- **The line at 0** = portfolio is at a new high (no drawdown)
- **The line dipping down** = portfolio has fallen from a previous peak
- **The deepest point** = the Maximum Drawdown (MDD)
- **Red shaded area** = accumulated "pain" below the peak — larger area means longer/deeper losing streaks
- **Line returning to 0** = portfolio recovered to a new all-time high

### What to look for
| Pattern | Meaning |
|---|---|
| Short, shallow dips | Small, quick losses — good |
| Long time below 0 | Extended losing streak — strategy struggling |
| Very deep dip | Large single loss or series of losses |
| Quickly returning to 0 | Fast recovery — good resilience |
| Never returning to 0 | Strategy never recovered from a loss |

### Our IS result
The deepest point is −4.94% (MDD). The drawdown chart shows brief dips recovering quickly, consistent with a strategy that uses time exits (15 sessions max) to prevent holding losing trades indefinitely.

---

## Chart 3 — Daily Position Chart (`position.svg`)

### What it shows
The **trading position (inventory) on each day**: are we long, short, or flat?

### How it is computed
```python
def plot_position(self, path):
    plt.step(self.tracking_dates, self.daily_inventory, color="black", where="post")
    plt.axhline(0, color="gray", linestyle="--", linewidth=0.8)
```
- `self.daily_inventory` = list of daily inventory values: +1, −1, or 0
- `plt.step(..., where="post")` = draws a **step chart** (horizontal line until the value changes, then vertical jump). This is appropriate for discrete position states.
- `plt.axhline(0, ...)` = dashed horizontal line at y=0 as a visual reference

### Axes
- **X-axis:** Date
- **Y-axis:** Position value — only 3 possible values:
  - **+1** = holding a LONG contract (betting price goes up)
  - **0** = flat, no open position
  - **−1** = holding a SHORT contract (betting price goes down)

### How to read it

```
+1 ─────╮              ╭────╮
         │              │    │
 0 ──────┤──────────────┤    ╰────────
         │
−1 ──────╯
         ↑              ↑
      death cross    golden cross
      → SHORT entry  → LONG entry
```

- **Flat line at +1** = holding a long position for multiple days
- **Flat line at −1** = holding a short position for multiple days
- **Flat line at 0** = no position (waiting for next signal)
- **Vertical jump from 0 to +1** = golden cross triggered, entered LONG
- **Vertical jump from +1 to 0** = exited LONG (by opposite signal, stop-loss, or time)
- **Vertical jump from 0 to −1** = death cross triggered, entered SHORT
- **Vertical jump from −1 to 0** = exited SHORT

### What to look for
| Pattern | Meaning |
|---|---|
| Mostly at +1 | Strategy is predominantly long (bullish bias) |
| Mostly at −1 | Strategy is predominantly short (bearish period) |
| Long stretches at 0 | Few signals, market in sideways/transitional phase |
| Rapid +1/−1 oscillation | Whipsaw signals — market is choppy, strategy is noise-trading |
| Consistent holds for many days | Signals are followed by sustained momentum |

### Our IS result
The chart shows frequent alternation between +1 and −1 with occasional flat periods, reflecting the dual SMA crossover firing regularly. During the 2022 bear market, the strategy held −1 (short) for extended periods — consistent with downward momentum. The IS exit breakdown: 38 SIGNAL exits + 8 TIME exits confirms most trades ended when the opposite crossover occurred (not forced by the time limit).

---

# Summary Table

| Output | What it answers | Better when |
|---|---|---|
| **Trades** | How many complete trades? | ≥ 30 (statistical significance) |
| **HPR** | Did the strategy make money overall? | Positive, as high as possible |
| **Monthly Return** | Average monthly profit? | Positive |
| **Annual Return** | Annualized growth rate? | Higher than risk-free rate (~6%) |
| **Sharpe Ratio** | Return per unit of total volatility? | > 1.0 (> 0 is acceptable) |
| **Sortino Ratio** | Return per unit of downside volatility? | > 1.0 (always ≥ Sharpe) |
| **MDD** | Worst losing streak? | Less negative (closer to 0) |
| **HPR chart** | How did the portfolio value evolve? | Steady upward slope |
| **Drawdown chart** | How severe were the losing periods? | Shallow dips, quick recovery |
| **Position chart** | What was the strategy doing each day? | Balanced longs/shorts, few whipsaws |

---

# Reading All Outputs Together — A Worked Example

Using our IS results:

```
Trades        :  46       ✓ well above 30 minimum
HPR           :  +9.50%   ✓ positive return
Monthly       :  +0.39%   ✓ slightly positive each month on average
Annual        :  +4.68%   ~ slightly below typical bank rate (5–7%)
Sharpe        :  −0.21    ✗ below risk-free on a risk-adjusted basis
Sortino       :  −0.31    ✗ below risk-free even counting only downside
MDD           :  −4.94%   ~ moderate; peak capital fell by up to 4.94%
```

**Narrative interpretation:**

The strategy made money (+9.50% over 2 years), generating about 46 trades — enough to draw statistical conclusions. The monthly return is slightly positive (+0.39%), meaning the strategy beats doing nothing. However, the daily returns are volatile: the Sharpe and Sortino are both negative, meaning a simple bank deposit would have offered a better risk-adjusted deal. The drawdown of −4.94% is manageable (you never lost more than ~5% of your capital at once). The position chart shows heavy SHORT usage in 2022 (bear market) and LONG usage in 2023 (recovery), consistent with the momentum strategy following the trend correctly.

**Conclusion:** The strategy has a positive directional edge, but the return-to-risk ratio needs improvement before it can be considered competitive.
