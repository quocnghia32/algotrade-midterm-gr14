"""
Database service — fetches daily close prices for the MACD momentum strategy.
"""

import psycopg2
import pandas as pd

from database.query import CLOSE_QUERY
from config.config import db_params


class DataService:
    def __init__(self):
        self.connection = psycopg2.connect(**db_params, connect_timeout=15)

    def get_close_price(self, from_date: str, to_date: str, contract: str) -> pd.DataFrame:
        """
        Returns daily close prices for the given contract and date range.

        Columns: date (datetime.date), tickersymbol (str), close (float)
        """
        cursor = self.connection.cursor()
        cursor.execute(CLOSE_QUERY, (contract, from_date, to_date))
        rows = list(cursor)
        cursor.close()
        df = pd.DataFrame(rows, columns=["datetime", "tickersymbol", "close"])
        df["close"] = df["close"].astype(float)
        df["datetime"] = pd.to_datetime(df["datetime"]).dt.date
        return df
