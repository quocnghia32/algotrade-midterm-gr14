"""
Data loader for MACD Momentum on VN30F1M.

Pulls daily close prices from the Algotrade database for both
in-sample (IS) and out-of-sample (OS) periods, then saves them
as CSV files under data/is/ and data/os/.

Usage:
    python data_loader.py
"""

import os
import pandas as pd
from database.data_service import DataService
from config.config import CONFIG


def init_dirs(*paths: str):
    for path in paths:
        os.makedirs(path, exist_ok=True)


def load_and_save(service: DataService, from_date: str, to_date: str, out_path: str):
    contract = CONFIG["contract"]
    print(f"  Querying {contract} close prices: {from_date} to {to_date} ...")
    df = service.get_close_price(from_date, to_date, contract)
    print(f"  Retrieved {len(df)} rows.")
    df.to_csv(out_path, index=False)
    print(f"  Saved -> {out_path}")
    return df


if __name__ == "__main__":
    init_dirs("data/is", "data/os")

    is_from = CONFIG["is_from_date"]
    is_to   = CONFIG["is_to_date"]
    os_from = CONFIG["os_from_date"]
    os_to   = CONFIG["os_to_date"]

    service = DataService()

    print("\n[1/2] Loading in-sample data ...")
    is_df = load_and_save(service, is_from, is_to, "data/is/VN30F1M_data.csv")

    print("\n[2/2] Loading out-of-sample data ...")
    os_df = load_and_save(service, os_from, os_to, "data/os/VN30F1M_data.csv")

    print("\nDone.")
    print(f"  IS : {len(is_df)} trading days  ({is_from} to {is_to})")
    print(f"  OS : {len(os_df)} trading days  ({os_from} to {os_to})")
