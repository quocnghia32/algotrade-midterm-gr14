"""
Backtesting module for MACD Momentum on VN30F1M (daily close prices).

Step 3 - Data Processing : process_data() cleans raw CSV and computes indicators.
Step 4 - In-Sample Backtest: run() simulates the strategy day-by-day.
"""

import numpy as np
from decimal import Decimal
from typing import List

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from config.config import CONFIG
from metrics.metric import Metric, get_returns

# --- Constants ---
FEE_PER_CONTRACT = Decimal(str(CONFIG["fee"])) * Decimal("100")  # 0.4 * 100 = 40
MULTIPLIER = Decimal("100")
RISK_FREE_DAILY = Decimal("0.00023")  # ~6% p.a. / 250 trading days

# Fixed indicator parameters
SLOW_WINDOW = 10   # fixed slow SMA window
MAX_HOLD    = 15   # fixed max holding period (sessions)


class Backtesting:
    """
    Daily Dual-SMA momentum backtester for VN30F1M.

    Strategy rules:
      - LONG  when SMA(fast) crosses above SMA(slow)
      - SHORT when SMA(fast) crosses below SMA(slow)
      - Exit: opposite SMA cross, stop-loss (stop_pct%), or time exit (max_hold sessions)
    """

    def __init__(
        self,
        capital: Decimal,
        printable: bool = True,
        slow_window: int = SLOW_WINDOW,
        max_hold: int = MAX_HOLD,
    ):
        self.capital = capital
        self.printable = printable
        self.slow_window = slow_window
        self.max_hold = max_hold

        self.metric: Metric = None

        # Position state
        self.inventory = 0              # +1 = LONG, -1 = SHORT, 0 = FLAT
        self.position_price = Decimal("0")
        self.hold_days = 0

        # History
        self.daily_assets: List[Decimal] = [capital]
        self.daily_returns: List[float] = []
        self.tracking_dates: list = []
        self.daily_inventory: List[int] = []
        self.transactions: List[dict] = []

    # ------------------------------------------------------------------
    # Step 3: Data Processing
    # ------------------------------------------------------------------

    @staticmethod
    def process_data(evaluation: bool = False) -> pd.DataFrame:
        """
        Load and clean VN30F1M daily close price CSV.

        Args:
            evaluation: True = use out-of-sample data (data/os/), else in-sample.
        Returns:
            Clean DataFrame with columns: datetime, tickersymbol, close
        """
        prefix = "data/os/" if evaluation else "data/is/"
        df = pd.read_csv(f"{prefix}VN30F1M_data.csv")

        df["datetime"] = pd.to_datetime(df["datetime"]).dt.date
        df["close"] = pd.to_numeric(df["close"], errors="coerce")
        df = df.drop_duplicates(subset="datetime").sort_values("datetime").reset_index(drop=True)
        df = df.dropna(subset=["close"])

        return df

    @staticmethod
    def compute_indicators(df: pd.DataFrame, fast_window: int) -> pd.DataFrame:
        """
        Compute dual-SMA crossover signals.
        Drops the first slow_window warm-up rows where SMA is NaN.
        """
        df = df.copy()

        df["sma_fast"]   = df["close"].rolling(fast_window).mean()
        df["sma_slow"]   = df["close"].rolling(SLOW_WINDOW).mean()

        df["cross_up"]   = (df["sma_fast"] > df["sma_slow"]) & (df["sma_fast"].shift(1) <= df["sma_slow"].shift(1))
        df["cross_down"] = (df["sma_fast"] < df["sma_slow"]) & (df["sma_fast"].shift(1) >= df["sma_slow"].shift(1))

        return df.dropna(subset=["sma_slow"]).reset_index(drop=True)

    # ------------------------------------------------------------------
    # Step 4: Backtesting simulation
    # ------------------------------------------------------------------

    def run(self, data: pd.DataFrame, fast_window: int = 12, stop_pct: float = 1.5):
        """
        Simulate the MACD momentum strategy on daily data.

        Args:
            data      : raw DataFrame from process_data() (no indicators yet).
            fast_window : fast EMA window for MACD.
            stop_pct  : stop-loss percentage (e.g. 1.5 means 1.5% from entry).
        """
        df = self.compute_indicators(data, fast_window)

        for _, row in df.iterrows():
            date       = row["datetime"]
            close      = Decimal(str(round(float(row["close"]), 1)))
            cross_up   = bool(row["cross_up"])
            cross_down = bool(row["cross_down"])

            cur_asset  = self.daily_assets[-1]
            fees_today = Decimal("0")

            # 1. Mark-to-market: price change on open position
            mtm = Decimal("0")
            if self.inventory != 0:
                sign = Decimal("1") if self.inventory > 0 else Decimal("-1")
                mtm = sign * (close - self.position_price) * MULTIPLIER
                self.position_price = close

            # 2. Exit check
            if self.inventory == 1:    # Holding LONG
                self.hold_days += 1
                stop_price = self.position_price * Decimal(str(1 - stop_pct / 100))
                sl = close <= stop_price
                opp = cross_down                          # opposite signal
                tm = self.hold_days >= self.max_hold
                if sl or opp or tm:
                    fees_today += FEE_PER_CONTRACT
                    reason = "SL" if sl else ("SIGNAL" if opp else "TIME")
                    self.transactions.append({
                        "date": date, "side": "EXIT_LONG",
                        "price": float(close), "reason": reason,
                    })
                    self.inventory = 0
                    self.hold_days = 0

            elif self.inventory == -1:  # Holding SHORT
                self.hold_days += 1
                stop_price = self.position_price * Decimal(str(1 + stop_pct / 100))
                sl = close >= stop_price
                opp = cross_up                            # opposite signal
                tm = self.hold_days >= self.max_hold
                if sl or opp or tm:
                    fees_today += FEE_PER_CONTRACT
                    reason = "SL" if sl else ("SIGNAL" if opp else "TIME")
                    self.transactions.append({
                        "date": date, "side": "EXIT_SHORT",
                        "price": float(close), "reason": reason,
                    })
                    self.inventory = 0
                    self.hold_days = 0

            # 3. Entry check (only when flat)
            if self.inventory == 0:
                if cross_up:
                    self.inventory = 1
                    self.position_price = close
                    self.hold_days = 0
                    fees_today += FEE_PER_CONTRACT
                    self.transactions.append({
                        "date": date, "side": "ENTRY_LONG",
                        "price": float(close), "reason": "SIGNAL",
                    })
                elif cross_down:
                    self.inventory = -1
                    self.position_price = close
                    self.hold_days = 0
                    fees_today += FEE_PER_CONTRACT
                    self.transactions.append({
                        "date": date, "side": "ENTRY_SHORT",
                        "price": float(close), "reason": "SIGNAL",
                    })

            # 4. Daily asset update
            new_asset = cur_asset + mtm - fees_today
            self.daily_returns.append(float(new_asset / cur_asset - 1))
            self.daily_assets.append(new_asset)
            self.tracking_dates.append(date)
            self.daily_inventory.append(self.inventory)

            if self.printable:
                print(
                    f"{date}  inv={self.inventory:+d}"
                    f"  asset={int(new_asset)}"
                )

        self.metric = Metric(self.daily_returns, None)

    # ------------------------------------------------------------------
    # Monthly tracking helper
    # ------------------------------------------------------------------

    def get_monthly_tracking(self) -> pd.DataFrame:
        df = pd.DataFrame({
            "date": pd.to_datetime(self.tracking_dates),
            "asset": [float(a) for a in self.daily_assets[1:]],
        })
        monthly = df.resample("ME", on="date").last().reset_index()
        monthly["date"] = monthly["date"].dt.date
        return monthly[["date", "asset"]]

    def trade_count(self) -> int:
        """Number of completed round-trips (entry+exit pairs)."""
        return sum(1 for t in self.transactions if t["side"].startswith("EXIT"))

    # ------------------------------------------------------------------
    # Plots
    # ------------------------------------------------------------------

    def plot_hpr(self, path: str = "result/backtest/hpr.svg"):
        assets = pd.Series([float(a) for a in self.daily_assets])
        hpr = ((assets / assets.iloc[0]) - 1) * 100

        plt.figure(figsize=(10, 6))
        plt.plot(self.tracking_dates, hpr.values[1:], color="black", label="Portfolio")
        plt.title("Holding Period Return Over Time")
        plt.xlabel("Date")
        plt.ylabel("HPR (%)")
        plt.grid(True)
        plt.legend()
        plt.tight_layout()
        plt.savefig(path, dpi=300, bbox_inches="tight")
        plt.close()

    def plot_drawdown(self, path: str = "result/backtest/drawdown.svg"):
        _, dds = self.metric.maximum_drawdown()

        plt.figure(figsize=(10, 6))
        plt.plot(self.tracking_dates, dds, color="black", label="Drawdown")
        plt.fill_between(self.tracking_dates, dds, 0, alpha=0.2, color="red")
        plt.title("Drawdown Over Time")
        plt.xlabel("Date")
        plt.ylabel("Drawdown")
        plt.grid(True)
        plt.tight_layout()
        plt.savefig(path, dpi=300, bbox_inches="tight")
        plt.close()

    def plot_position(self, path: str = "result/backtest/position.svg"):
        plt.figure(figsize=(10, 4))
        plt.step(self.tracking_dates, self.daily_inventory, color="black", where="post")
        plt.axhline(0, color="gray", linestyle="--", linewidth=0.8)
        plt.title("Daily Position (Inventory)")
        plt.xlabel("Date")
        plt.ylabel("Position (+1 Long / -1 Short / 0 Flat)")
        plt.grid(True)
        plt.tight_layout()
        plt.savefig(path, dpi=300, bbox_inches="tight")
        plt.close()


# ------------------------------------------------------------------
# Step 4 entry-point
# ------------------------------------------------------------------

if __name__ == "__main__":
    from config.config import BEST_CONFIG

    bt = Backtesting(capital=Decimal("5e5"))

    data = bt.process_data()
    bt.run(data, fast_window=BEST_CONFIG["fast_window"], stop_pct=BEST_CONFIG["stop_pct"])

    sharpe  = bt.metric.sharpe_ratio(float(RISK_FREE_DAILY)) * np.sqrt(250)
    sortino = bt.metric.sortino_ratio(float(RISK_FREE_DAILY)) * np.sqrt(250)
    mdd, _  = bt.metric.maximum_drawdown()
    monthly_df = bt.get_monthly_tracking()
    returns = get_returns(monthly_df)

    print("\n--- In-Sample Backtesting Results ---")
    print(f"Trades (round-trips) : {bt.trade_count()}")
    print(f"Sharpe Ratio         : {sharpe:.4f}")
    print(f"Sortino Ratio        : {sortino:.4f}")
    print(f"Maximum Drawdown     : {mdd:.4f}")
    print(f"HPR                  : {bt.metric.hpr() * 100:.2f}%")
    print(f"Monthly Return       : {returns['monthly_return'] * 100:.2f}%")
    print(f"Annual Return        : {returns['annual_return'] * 100:.2f}%")

    bt.plot_hpr()
    bt.plot_drawdown()
    bt.plot_position()
    print("\nCharts saved to result/backtest/")
