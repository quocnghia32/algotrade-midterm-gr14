# Hypothesis: Dual SMA Momentum on VN30F1M

## OBSERVATION

VN30F1M establishes clear directional trends — driven by institutional order flows, index
rebalancing, and macro events — that persist for several sessions. These trends are reliably
detected when a short-term moving average diverges from a medium-term moving average:
the fast average leads price, the slow average lags, and their crossover marks the point where
short-term momentum has shifted direction.

---

## Trading Hypothesis

> When the 6-day SMA of VN30F1M crosses above the 10-day SMA, short-term upward momentum
> has established and is likely to persist for multiple sessions. When it crosses below, downward
> momentum dominates.

---

## Strategy

**Buy (Long)** when SMA(6) crosses above SMA(10) — a "golden cross" signaling upward momentum.

**Sell (Short)** when SMA(6) crosses below SMA(10) — a "death cross" signaling downward momentum.

**Close** the position when the opposite crossover occurs, a stop-loss is hit, or the maximum
holding period expires.

---

## Operationalization

| Concept | Operationalized | Meaning |
|---|---|---|
| Short-term average | SMA6 = mean(Close, 6 days) | Fast-reacting moving average |
| Medium-term average | SMA10 = mean(Close, 10 days) | Slow-moving trend anchor |
| Golden cross (Long) | SMA6[t] > SMA10[t] AND SMA6[t-1] ≤ SMA10[t-1] | Fast MA just crossed above slow MA |
| Death cross (Short) | SMA6[t] < SMA10[t] AND SMA6[t-1] ≥ SMA10[t-1] | Fast MA just crossed below slow MA |
| Stop Loss | Close moves 2.5% against entry direction | Momentum assumption falsified |
| Time Exit | Position held > 15 sessions | No decisive move materialized |

---

## Rule Set

| Rule Element | Detail |
|---|---|
| **Target Market** | VN30F1M — VN30 Index Front-Month Futures |
| **Entry Logic** | LONG if SMA6 crosses above SMA10; SHORT if SMA6 crosses below SMA10 |
| **Position Sizing** | 1 contract per trade; at most 1 open position at a time |
| **Exit Logic** | Opposite SMA cross; Stop Loss: 2.5% from entry; Time exit: 15 sessions |
| **Execution Logic** | Limit Order (LO) at session close; fee = 0.4 VND/side |
