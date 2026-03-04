"""
Step 5 - Optimization: find the best fast_window and stop_pct on in-sample data.

Objective: maximize annualized Sharpe ratio.
Saves the best parameters to parameter/optimized_parameter.json.

Usage:
    python optimization.py
"""

import json
import logging
import numpy as np
from decimal import Decimal

import optuna
from optuna.samplers import TPESampler
optuna.logging.set_verbosity(optuna.logging.WARNING)

from config.config import OPTIMIZATION_CONFIG
from backtesting import Backtesting, RISK_FREE_DAILY


class OptunaCallback:
    def __init__(self):
        logging.basicConfig(
            filename="result/optimization/optimization_log.csv",
            format="%(message)s",
            filemode="w",
        )
        logger = logging.getLogger()
        logger.setLevel(logging.DEBUG)
        self.logger = logger
        self.logger.info("trial,fast_window,stop_pct,sharpe")


    def __call__(self, _: optuna.study.Study, trial: optuna.trial.FrozenTrial):
        self.logger.info(
            "%s,%s,%s,%s",
            trial.number,
            trial.params.get("fast_window"),
            trial.params.get("stop_pct"),
            trial.value,
        )


if __name__ == "__main__":
    data = Backtesting.process_data(evaluation=False)

    def objective(trial: optuna.Trial) -> float:
        fast_window = trial.suggest_int(
            "fast_window",
            int(OPTIMIZATION_CONFIG["fast_window"][0]),
            int(OPTIMIZATION_CONFIG["fast_window"][1]),
        )
        stop_pct = trial.suggest_float(
            "stop_pct",
            OPTIMIZATION_CONFIG["stop_pct"][0],
            OPTIMIZATION_CONFIG["stop_pct"][1],
            step=0.1,
        )

        bt = Backtesting(capital=Decimal("5e5"), printable=False)
        bt.run(data, fast_window=fast_window, stop_pct=stop_pct)

        trades = bt.trade_count()
        if trades < 30:
            return -99.0

        sharpe = bt.metric.sharpe_ratio(float(RISK_FREE_DAILY)) * np.sqrt(250)
        return sharpe

    callback = OptunaCallback()
    study = optuna.create_study(
        sampler=TPESampler(seed=OPTIMIZATION_CONFIG["random_seed"]),
        direction="maximize",
    )
    study.optimize(
        objective,
        n_trials=OPTIMIZATION_CONFIG["no_trials"],
        callbacks=[callback],
    )

    best = study.best_params
    print("\n--- Optimization Complete ---")
    print(f"Trials       : {OPTIMIZATION_CONFIG['no_trials']}")
    print(f"fast_window  : {best['fast_window']}")
    print(f"stop_pct     : {best['stop_pct']}")
    print(f"Best Sharpe  : {study.best_value:.4f}")

    # Verify trade count on best params
    bt_verify = Backtesting(capital=Decimal("5e5"), printable=False)
    bt_verify.run(data, fast_window=best["fast_window"], stop_pct=best["stop_pct"])
    print(f"Trades (IS)  : {bt_verify.trade_count()}")

    with open("parameter/optimized_parameter.json", "w", encoding="utf-8") as f:
        json.dump({"fast_window": best["fast_window"], "stop_pct": best["stop_pct"]}, f, indent=4)
    print("Saved -> parameter/optimized_parameter.json")
