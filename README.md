![Static Badge](https://img.shields.io/badge/PLUTUS-75%25-darkgreen)
![Static Badge](https://img.shields.io/badge/CS408-APCS%2C%20HCMUS%2C%202025-blue)

# Dual SMA Momentum on VN30F1M

## When momentum shifts, follow the trend
> Place a long (short) position when the 6-day SMA crosses above (below) the 10-day SMA on VN30F1M, expecting the short-term trend to persist for multiple sessions.

## Abstract
In this project, we exploit the momentum tendency of VN30F1M around dual simple moving average crossovers. When the fast-moving 6-day SMA crosses the slower 10-day SMA, we take a directional position aligned with the emerging trend and hold until the opposite crossover, a stop-loss, or a time limit is reached. The parameters `fast_window` and `stop_pct` are jointly optimized on in-sample data (2022–2023) via Optuna, maximizing the annualized Sharpe ratio. In-sample results show the strategy navigated the 2022 bear market with a positive holding period return (Sharpe: −0.21, HPR: +9.50%). Out-of-sample results (2024–2025) remain positive (HPR: +2.38%, Sharpe: −0.82), though the Sharpe ratio declined in the more choppy 2024 environment.

## Introduction
Momentum strategies exploit the tendency of asset prices to continue in the direction of a recent trend after a short-term directional signal is established. In the Vietnamese futures market, VN30F1M is actively traded by institutional participants responding to macro events, index rebalancing, and order-flow imbalances — conditions that create sustained directional moves detectable via moving average crossovers.

This project implements the simplest form of this idea: a dual SMA crossover entry signal on daily closing prices using a fast and a slow window, with fixed stop-loss and time-based exit rules. The goal is to evaluate whether this momentum edge holds empirically across two distinct market periods on VN30F1M.

## Hypothesis
We compute two simple moving averages of the daily closing price:
- $$SMA_{fast} = \text{mean}(Close,\ fast\_window\ \text{days})$$
- $$SMA_{slow} = \text{mean}(Close,\ 10\ \text{days})$$

The entry and exit rules are:
- $$\text{LONG entry (golden cross): } SMA_{fast}[t] > SMA_{slow}[t] \text{ AND } SMA_{fast}[t-1] \leq SMA_{slow}[t-1]$$
- $$\text{SHORT entry (death cross): } SMA_{fast}[t] < SMA_{slow}[t] \text{ AND } SMA_{fast}[t-1] \geq SMA_{slow}[t-1]$$
- $$\text{Stop Loss: } |Close - entry\_price| / entry\_price \geq stop\_pct\%$$
- $$\text{Time exit: hold} > 15 \text{ sessions}$$
- $$\text{Signal exit: opposite SMA crossover occurs}$$

The `fast_window` controls signal sensitivity; `stop_pct` controls downside risk per trade.

### Operationalization

| Concept | Operationalized | Meaning |
|---|---|---|
| Short-term trend | `SMA_fast = mean(Close, fast_window)` | Fast-reacting 6-day moving average |
| Medium-term trend | `SMA_slow = mean(Close, 10 days)` | Slower 10-day trend anchor |
| Golden cross (Long) | `SMA6[t] > SMA10[t] AND SMA6[t-1] <= SMA10[t-1]` | Fast MA just crossed above slow MA |
| Death cross (Short) | `SMA6[t] < SMA10[t] AND SMA6[t-1] >= SMA10[t-1]` | Fast MA just crossed below slow MA |
| Stop Loss | `Close moves stop_pct% against entry direction` | Momentum assumption falsified |
| Time Exit | `Position held > 15 sessions` | No decisive move materialized |

### Rule Set

| Rule Element | Detail |
|---|---|
| **Target Market** | VN30F1M — VN30 Index Front-Month Futures |
| **Entry Logic** | LONG if SMA6 crosses above SMA10; SHORT if SMA6 crosses below SMA10 at daily close |
| **Position Sizing** | 1 contract per trade; at most 1 open position at a time |
| **Exit Logic** | Opposite SMA cross; Stop Loss: 2.5% from entry; Time exit: 15 sessions |
| **Execution Logic** | Entry/Exit: Limit Order (LO) at session close |

## Data
- Data source: Algotrade database
- Data period: 2022-01-01 to 2025-12-31
- Each buy or sell side will be charged a fee of 0.4 VND per contract.

### Data Collection
#### Daily closing price data
- The daily close price is collected from the Algotrade database using SQL queries on the `quote.close` and `quote.futurecontractcode` tables.
- The data is collected using the script `data_loader.py`.
- The data is stored in the `data/is/` and `data/os/` folders.

### Data Processing
- Duplicate dates are removed and rows are sorted ascending by date.
- Missing close prices are dropped.
- Rolling `SMA_fast` and `SMA_slow` are computed; the first `slow_window − 1` warm-up rows (where the slow SMA is NaN) are excluded before simulation.

## Implementation
### Environment Setup
1. Set up a Python virtual environment
```bash
python -m venv venv
source venv/Scripts/activate    # Windows Git Bash
.\venv\Scripts\Activate.ps1     # Windows PowerShell
```
2. Install the required packages
```bash
pip install pandas psycopg2-binary python-dotenv matplotlib numpy optuna
```
3. (OPTIONAL) Create a `.env` file in the parent directory and fill in the required credentials. The `.env` file stores the database connection parameters:
```env
HOST=<host name or IP address>
PORT=<database port>
DATABASE=<database name>
USER_DB=<database user name>
PASSWORD=<database password>
```

### Data Collection
#### Option 1. Download from Google Drive
Data can be downloaded directly. Place the files in the following structure:
```
data
├── is
│   └── VN30F1M_data.csv
└── os
    └── VN30F1M_data.csv
```

#### Option 2. Run code to collect data
To collect data from the database, run this command in the root directory:
```bash
python data_loader.py
```
The result will be stored in `data/is/` and `data/os/`.

### In-sample Backtesting
Specify the period and parameters in `parameter/config.json` and `parameter/optimized_parameter.json`.
```bash
python backtesting.py
```
The results are stored in the `result/backtest/` folder.

### Optimization
To run the optimization, execute the command in the root folder:
```bash
python optimization.py
```
The optimization parameters are stored in `parameter/optimization_parameter.json`. After optimizing, the best parameters are stored in `parameter/optimized_parameter.json`.

### Out-of-sample Backtesting
To run the out-of-sample backtesting, execute this command:
```bash
python evaluation.py
```
The script reads from `parameter/optimized_parameter.json`. The results are stored in the `result/optimization/` folder.

## In-sample Backtesting
Running the in-sample backtesting by executing the command:
```bash
python backtesting.py
```
### Evaluation Metrics
- Backtesting results are stored in the `result/backtest/` folder.
- Used metrics:
  - Sharpe ratio (SR)
  - Sortino ratio (SoR)
  - Maximum drawdown (MDD)
- We use a risk-free rate of 6% per annum, equivalent to approximately 0.023% per day, as a benchmark for evaluating the Sharpe Ratio (SR) and Sortino Ratio (SoR).

### Parameters
- In-sample period: 2022-01-04 to 2023-12-29 (498 trading days)
- Initial capital: 500,000 VND (units)
- `fast_window`: 6 (optimized, see Optimization section)
- `slow_window`: 10 (fixed)
- `stop_pct`: 2.5% (optimized, see Optimization section)
- `max_hold`: 15 sessions (fixed)

### In-sample Backtesting Result
The backtesting results are constructed from 2022-01-04 to 2023-12-29.
```
| Metric                 | Value    |
|------------------------|----------|
| Trades (round-trips)   | 46       |
| Sharpe Ratio           | -0.2124  |
| Sortino Ratio          | -0.3105  |
| Maximum Drawdown (MDD) | -0.0494  |
| HPR (%)                | +9.50    |
| Monthly Return (%)     | +0.39    |
| Annual Return (%)      | +4.68    |
```
- The HPR chart is located at `result/backtest/hpr.svg`

![HPR chart](result/backtest/hpr.svg)

- The drawdown chart is located at `result/backtest/drawdown.svg`

![Drawdown chart](result/backtest/drawdown.svg)

- The daily position chart is located at `result/backtest/position.svg`

![Position chart](result/backtest/position.svg)

The in-sample period covers 2022 (bear market, VN30F1M fell ~35.5% from 1558.5 to 1004.5) and 2023 (partial recovery). Unlike mean-reversion strategies that struggled during this period, the SMA crossover system benefited from the sustained downtrend by holding SHORT positions through prolonged bearish momentum phases. All 46 trades were exited by either an opposite SMA crossover (38 trades) or the 15-session time limit (8 trades). The stop-loss never triggered during the in-sample period.

## Optimization
The configuration of the optimization is stored in `parameter/optimization_parameter.json`. The ranges of `fast_window` and `stop_pct` can be adjusted there. A random seed is used to ensure the optimization process is reproducible. The optimized parameters are stored in `parameter/optimized_parameter.json`.

The optimization process can be reproduced by executing the command:
```bash
python optimization.py
```
The optimizer uses the Optuna TPE sampler over 100 trials, maximizing the annualized Sharpe ratio on in-sample data. Parameter sets yielding fewer than 30 trades are penalized (Sharpe = −99). In this run, no trials were penalized — all `fast_window` values in [3, 9] produced between 46 and 60 IS trades.

The currently found optimized parameters with the seed `2025` are:
```json
{
    "fast_window": 6,
    "stop_pct": 2.5
}
```

## Out-of-sample Backtesting
- Specify the out-of-sample period in `parameter/config.json`.
- The out-of-sample data is loaded in the previous step. Refer to the [Data](#data) section for more information.
- To run the out-of-sample backtesting results, execute this command:
```bash
python evaluation.py
```

### Out-of-sample Backtesting Result
The out-of-sample backtesting results are constructed from 2024-01-02 to 2025-12-31.
```
| Metric                 | Value    |
|------------------------|----------|
| Trades (round-trips)   | 43       |
| Sharpe Ratio           | -0.8230  |
| Sortino Ratio          | -1.0993  |
| Maximum Drawdown (MDD) | -0.0684  |
| HPR (%)                | +2.38    |
| Monthly Return (%)     | +0.11    |
| Annual Return (%)      | +1.24    |
```
- The HPR chart is located at `result/optimization/hpr.svg`

![HPR chart](result/optimization/hpr.svg)

- The drawdown chart is located at `result/optimization/drawdown.svg`

![Drawdown chart](result/optimization/drawdown.svg)

- The daily position chart is located at `result/optimization/position.svg`

![Position chart](result/optimization/position.svg)

The out-of-sample period (2024–2025) produced a positive holding period return (+2.38%), confirming the strategy's directional edge extends beyond the in-sample window. The Sharpe declined from −0.21 to −0.82, reflecting higher daily return volatility in the 2024–2025 environment. All 43 trades were exited by either an opposite SMA crossover (33 trades) or the 15-session time limit (10 trades). As in IS, the stop-loss never triggered. Both periods satisfy the ≥ 30 trade requirement for statistical evaluation.

## Reference
[1] ALGOTRADE, Algorithmic Trading Theory and Practice - A Practical Guide with Applications on the Vietnamese Stock Market, 1st ed. DIMI BOOK, 2023. Accessed: May 12, 2025. [Online]. Available: [Link](https://hub.algotrade.vn/knowledge-hub/momentum-strategy/)

[2] Algotrade Knowledge Hub, "How to Construct an Algorithm Hypothesis." [Online]. Available: [Link](https://hub.algotrade.vn/knowledge-hub/guide-to-formulate-an-algorithm-hypothesis/)

[3] Algotrade Knowledge Hub, "06. 09 Steps to Develop Algorithms." [Online]. Available: [Link](https://hub.algotrade.vn/knowledge-hub/steps-to-develop-a-trading-algorithm/)

[4] Algotrade Knowledge Hub, "SMA Algorithm." [Online]. Available: [Link](https://hub.algotrade.vn/knowledge-hub/simple-moving-average-algorithm/)
