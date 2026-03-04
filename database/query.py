"""
SQL queries for MACD momentum strategy.
Only daily close price is needed — no intraday tick data.
"""

CLOSE_QUERY = """
  SELECT c.datetime, c.tickersymbol, c.price
  FROM quote.close c
  JOIN quote.futurecontractcode fc
    ON c.datetime = fc.datetime AND fc.tickersymbol = c.tickersymbol
  WHERE fc.futurecode = %s
    AND c.datetime BETWEEN %s AND %s
  ORDER BY c.datetime
"""
