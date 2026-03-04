# Trading Hypothesis Report

**Course:** CS408 – Computational Finance / Algorithmic Trading
**Strategy Archetype:** Momentum (Trend-Following)
**Instrument:** VN30F1M (VN30 Index Front-Month Futures)

---

## 1. Hypothesis Statement

> **When the MACD line crosses above its signal line while the VN30F1M closing price is above the
> 50-day EMA (trend-up context), a short-term bullish momentum phase has begun and is likely to
> persist for several sessions. Conversely, when the MACD line crosses below its signal line while
> price is below the 50-day EMA (trend-down context), bearish momentum dominates.**

VN30F1M futures closely track the VN30 equity index due to continuous institutional arbitrage.
Large-cap constituent stocks react in waves to macro news, index rebalancing flows, and foreign
fund movements, creating momentum episodes where price trends persist for days to weeks. The
MACD indicator captures this by measuring the divergence between fast and slow exponential
moving averages, while the EMA50 trend filter ensures trades are taken only in the direction of
the prevailing trend — filtering out false signals in choppy, sideways conditions.

---

## 2. Why This Hypothesis Is Better Than Pure Mean-Reversion

The previous Z-score mean-reversion strategy suffered large losses during the 2022 bear market
because it kept buying into a persistent downtrend ("catching a falling knife"). A momentum/
trend-following approach solves this structurally:

- In a **bear market** (2022): MACD quickly crosses bearish, price is below EMA50 → strategy
  goes SHORT, profiting from the sustained decline.
- In a **bull market** (2023 recovery): MACD crosses bullish, price above EMA50 → strategy
  goes LONG.
- In a **sideways market** (2024–2025): the EMA50 trend filter suppresses false entries;
  positions are only taken when there is genuine directional momentum.

---

## 3. Source of Alpha

The alpha comes from two behavioral phenomena documented in finance literature:

1. **Momentum persistence**: Positive feedback loops — driven by investor herding, FOMO, and
   delayed information processing — cause trends to persist beyond fundamental justification
   (Jegadeesh & Titman, 1993; Carhart, 1997).

2. **Trend-filter confirmation**: Requiring price to be on the correct side of EMA50 eliminates
   trades that run counter to institutional order flow, dramatically improving the win rate compared
   to raw MACD crossovers alone (as demonstrated in DuoMA, CS408 2025).

---

## 4. Operationalization (From Qualitative to Quantitative)

| Qualitative Term | Quantitative Definition | Symbol |
|---|---|---|
| "Short-term momentum" | MACD = EMA(fast) − EMA(slow) | MACD_t |
| "Momentum signal line" | Signal = EMA(signal_window) of MACD | Signal_t |
| "Bullish crossover" | MACD_t > Signal_t AND MACD_{t-1} ≤ Signal_{t-1} | bull_cross |
| "Bearish crossover" | MACD_t < Signal_t AND MACD_{t-1} ≥ Signal_{t-1} | bear_cross |
| "Uptrend context" | Close_t > EMA50_t | trend_up |
| "Downtrend context" | Close_t < EMA50_t | trend_down |
| "Momentum failed" | Price moves stop_pct% against entry | stop_hit |
| "No move" | Position held > max_hold sessions | time_exit |

**MACD formula:**

```
EMA(N)_t = Price_t × k + EMA(N)_{t-1} × (1 − k),   k = 2 / (N + 1)
MACD_t   = EMA(fast)_t − EMA(slow)_t
Signal_t = EMA(signal_window) of MACD_t
```

---

## 5. Independent Variables (Inputs / "If")

| Variable | Formula | Role |
|---|---|---|
| MACD line | EMA(fast_window) − EMA(slow_window) | Momentum detector |
| Signal line | EMA(signal_window) of MACD | Crossover trigger |
| EMA50 | EMA(50) of Close | Trend direction filter |
| stop_pct | Optimized parameter (%) | Stop-loss level |
| max_hold | Optimized parameter (days) | Time-based exit |

---

## 6. Dependent Variable (Output / "Then")

| Variable | Definition |
|---|---|
| Trade Signal | **LONG** if bull_cross AND Close > EMA50; **SHORT** if bear_cross AND Close < EMA50; **HOLD** otherwise |
| Expected outcome | Price continues in signal direction for multiple sessions, yielding a positive P&L |

---

## 7. Set of Rules (Five Pillars)

### 7.1 Target Market (Universe)
- **Instrument:** VN30F1M — VN30 Index Front-Month Futures
- **Rationale:** High liquidity, institutional arbitrage anchors price to VN30 index, momentum
  episodes are well-defined and persistent

### 7.2 Entry Logic (Signal)
- **Long Entry:** MACD crosses above Signal AND Close > EMA50 at daily close
- **Short Entry:** MACD crosses below Signal AND Close < EMA50 at daily close
- **No pyramiding:** Only 1 open position at a time; no new signal while a position is open

### 7.3 Position Sizing
- **Fixed sizing:** 1 contract per trade
- **Rationale:** Ensures statistical significance (≥ 30 trades per period); avoids compounding
  risk from martingale-style sizing

### 7.4 Exit Logic

| Exit Type | Condition | Action |
|---|---|---|
| Opposite Signal | Opposite MACD cross occurs | Close position at end of day |
| Stop Loss | Price moves `stop_pct`% against entry direction | Close position immediately |
| Time Exit | Position held for more than `max_hold` sessions | Close position regardless of P&L |

### 7.5 Execution Logic
- **Order type:** Limit Order (LO) at session close
- **Fee assumption:** 0.4 VND per side (total 0.8 VND round-trip)
- **Cost constraint:** The expected momentum move per trade must exceed round-trip fees

---

## 8. Falsifiability Criteria

The hypothesis is **falsified** if, after ≥ 30 trades, one or more of the following hold in both
in-sample and out-of-sample periods:
- Sharpe Ratio < 0 (strategy destroys value after costs)
- Win rate < 40% (MACD momentum does not persist after crossover)
- Maximum Drawdown > 30% (risk is unacceptable)

---

## 9. Risk Awareness

| Risk | Description | Mitigation |
|---|---|---|
| Whipsaw | MACD crosses rapidly in choppy market → many small losses | EMA50 trend filter prevents trades against the trend |
| Delayed Entry | MACD is a lagging indicator → entry after move has started | Accept smaller per-trade profit; use stop-loss to cap risk |
| Regime Change | Sudden reversal (macro shock) breaks momentum | Stop-loss at `stop_pct`% + time exit cap at `max_hold` |
| Over-optimization | Too many parameters fitted to IS data | Only optimize `fast_window`; keep `slow_window`, `signal_window` fixed |

---

## 10. Data Requirements

| Data | Period | Source |
|---|---|---|
| VN30F1M daily close | 2022-01-01 to 2023-12-31 (In-sample) | Algotrade database |
| VN30F1M daily close | 2024-01-01 to 2025-04-29 (Out-of-sample) | Algotrade database |

Warm-up period: 50 trading days (for EMA50 to stabilize) before first signal.

---

## 11. References

[1] ALGOTRADE, *Algorithmic Trading Theory and Practice*, 1st ed. DIMI BOOK, 2023.
[Online]. Available: [Link](https://hub.algotrade.vn/knowledge-hub/momentum-strategy/)

[2] Algotrade Knowledge Hub, "Introduction to SMA Algorithm."
[Online]. Available: [Link](https://hub.algotrade.vn/knowledge-hub/introduction-to-sma-algorithm/)

[3] Algotrade Knowledge Hub, "12. Trading Strategy Overview."
[Online]. Available: [Link](https://hub.algotrade.vn/knowledge-hub/algorithmic-trading-strategies/)

[4] N. Jegadeesh and S. Titman, "Returns to Buying Winners and Selling Losers: Implications
for Stock Market Efficiency," *Journal of Finance*, vol. 48, no. 1, pp. 65–91, 1993.

[5] DuoMA (CS408 – APCS, HCMUS, 2025), MACD + EMA momentum strategy on VN30F1M.
[Online]. Available: [Link](https://github.com/algotrade-course/DuoMA)

[6] CS408 Week 3 Handout – *The Architecture of Logic: Constructing the Set of Rules*, 2025.
