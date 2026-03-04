"""
Metric calculations: Sharpe, Sortino, MDD, HPR, monthly/annual return.
"""

from typing import List
import pandas as pd
import numpy as np


def get_returns(monthly_df: pd.DataFrame) -> dict:
    """
    Compute monthly and annualized returns from a monthly asset series.

    Args:
        monthly_df: DataFrame with columns ["date", "asset"] at monthly frequency.
    Returns:
        dict with "monthly_return" and "annual_return".
    """
    monthly_df = monthly_df.copy()
    monthly_df["monthly_return"] = monthly_df["asset"].pct_change()
    monthly_df = monthly_df.astype({"monthly_return": float})

    annual_return = (
        np.prod(1 + monthly_df["monthly_return"].dropna())
        ** (12 / len(monthly_df["monthly_return"].dropna()))
        - 1
    )

    return {
        "monthly_return": monthly_df["monthly_return"].mean(),
        "annual_return": annual_return,
    }


class Metric:
    """Sharpe, Sortino, MDD, HPR."""

    def __init__(self, period_returns: List[float], benchmark_returns):
        self.period_returns = period_returns
        self.benchmark_returns = benchmark_returns

    def hpr(self) -> float:
        return float((np.cumprod(1 + np.array(self.period_returns)) - 1)[-1])

    def sharpe_ratio(self, risk_free_return: float) -> float:
        if not self.period_returns:
            raise ValueError("period_returns is empty")
        excess = [r - risk_free_return for r in self.period_returns]
        return float(np.mean(excess) / np.std(self.period_returns, ddof=1))

    def sortino_ratio(self, risk_free_return: float) -> float:
        if not self.period_returns:
            raise ValueError("period_returns is empty")
        downside = [min(0.0, r - risk_free_return) for r in self.period_returns]
        downside_risk = float(np.sqrt(np.mean([d ** 2 for d in downside])))
        return float((np.mean(self.period_returns) - risk_free_return) / downside_risk)

    def maximum_drawdown(self):
        if not self.period_returns:
            raise ValueError("period_returns is empty")
        peak = 1.0
        cur = 1.0
        mdd = 0.0
        dds = []
        for r in self.period_returns:
            cur *= 1 + r
            peak = max(peak, cur)
            dd = cur / peak - 1
            dds.append(dd)
            mdd = min(mdd, dd)
        return mdd, dds
