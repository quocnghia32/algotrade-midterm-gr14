"""
Step 6 - Out-of-Sample Backtesting: evaluate the optimized strategy on unseen data.

Reads the best parameters from parameter/optimized_parameter.json and runs
the strategy on the out-of-sample period. Saves charts to result/optimization/.

Usage:
    python evaluation.py
"""

import numpy as np
from decimal import Decimal

from config.config import BEST_CONFIG
from backtesting import Backtesting, RISK_FREE_DAILY
from metrics.metric import get_returns


if __name__ == "__main__":
    fast_window = BEST_CONFIG["fast_window"]
    stop_pct    = BEST_CONFIG["stop_pct"]
    print(f"Using optimized fast_window={fast_window}, stop_pct={stop_pct}")

    data = Backtesting.process_data(evaluation=True)
    bt   = Backtesting(capital=Decimal("5e5"))
    bt.run(data, fast_window=fast_window, stop_pct=stop_pct)

    sharpe  = bt.metric.sharpe_ratio(float(RISK_FREE_DAILY)) * np.sqrt(250)
    sortino = bt.metric.sortino_ratio(float(RISK_FREE_DAILY)) * np.sqrt(250)
    mdd, _  = bt.metric.maximum_drawdown()
    monthly_df = bt.get_monthly_tracking()
    returns = get_returns(monthly_df)

    print("\n--- Out-of-Sample Backtesting Results ---")
    print(f"Trades (round-trips) : {bt.trade_count()}")
    print(f"Sharpe Ratio         : {sharpe:.4f}")
    print(f"Sortino Ratio        : {sortino:.4f}")
    print(f"Maximum Drawdown     : {mdd:.4f}")
    print(f"HPR                  : {bt.metric.hpr() * 100:.2f}%")
    print(f"Monthly Return       : {returns['monthly_return'] * 100:.2f}%")
    print(f"Annual Return        : {returns['annual_return'] * 100:.2f}%")

    bt.plot_hpr(path="result/optimization/hpr.svg")
    bt.plot_drawdown(path="result/optimization/drawdown.svg")
    bt.plot_position(path="result/optimization/position.svg")
    print("\nCharts saved to result/optimization/")
