# Database Guide: Algotrade PostgreSQL
### Schema, Sample Data, SQL Explained — VN30F1M Project

---

## Overview

The project reads from a **read-only PostgreSQL database** hosted by Algotrade at `api.algotrade.vn`.

- **Database name:** `algotradeDB`
- **PostgreSQL version:** 13.5
- **Total schemas:** 5 (`public`, `quote`, `financial`, `pg_catalog`, `information_schema`)
- **We only use the `quote` schema**

The `quote` schema contains **38 tables**, each storing one type of market data (close price, open price, bid, ask, volume, etc.). Our strategy only needs **2 of them**:

| Table | What it stores |
|---|---|
| `quote.close` | Daily closing price for every ticker, every day |
| `quote.futurecontractcode` | Maps abstract future codes (VN30F1M) to real contract tickers (VN30F2201) |

---

## Table 1: `quote.close`

### Schema

```sql
CREATE TABLE quote.close (
    datetime      DATE           NOT NULL,
    tickersymbol  VARCHAR(11)    NOT NULL,
    price         NUMERIC
);
```

| Column | Type | Nullable | Description |
|---|---|---|---|
| `datetime` | DATE | NOT NULL | Trading day |
| `tickersymbol` | VARCHAR(11) | NOT NULL | Exact contract code (e.g., `VN30F2201`) |
| `price` | NUMERIC | YES | Closing price in VND points |

### Stats
- **Total rows (all tickers):** 6,431,886
- **Rows for VN30F\* futures only:** 5,136
- **Date range for VN30F\*:** 2021-01-04 to 2026-03-03

### Sample Rows

```
datetime    | tickersymbol | price
------------+--------------+--------
2022-01-04  | VN30F2201    | 1558.50
2022-01-04  | VN30F2202    | 1555.40
2022-01-04  | VN30F2203    | 1555.90
2022-01-04  | VN30F2206    | 1555.00
2022-01-05  | VN30F2201    | 1549.00
2022-01-05  | VN30F2202    | 1547.00
2022-01-05  | VN30F2203    | 1548.00
2022-01-05  | VN30F2206    | 1545.50
2022-01-06  | VN30F2201    | 1545.10
2022-01-06  | VN30F2202    | 1543.00
```

**Observation:** On any given day, **multiple contracts trade simultaneously** — January 2022 trades at the same time as March 2022 and June 2022. This is normal for futures markets. We only want the **front-month** contract (the most liquid, nearest expiry).

---

## Table 2: `quote.futurecontractcode`

### Schema

```sql
CREATE TABLE quote.futurecontractcode (
    tickersymbol  VARCHAR(11)    NOT NULL,
    datetime      DATE           NOT NULL,
    futurecode    VARCHAR(11)    NOT NULL
);
```

| Column | Type | Nullable | Description |
|---|---|---|---|
| `tickersymbol` | VARCHAR(11) | NOT NULL | Real contract ticker (e.g., `VN30F2201`) |
| `datetime` | DATE | NOT NULL | Trading day |
| `futurecode` | VARCHAR(11) | NOT NULL | Abstract label (e.g., `VN30F1M`) |

### Stats
- **Total rows:** 8,757
- **Rows for VN30F1M only:** 2,233

### Sample Rows

```
tickersymbol | datetime   | futurecode
-------------+------------+-----------
VN30F2201    | 2022-01-04 | VN30F1M
VN30F2201    | 2022-01-05 | VN30F1M
VN30F2201    | 2022-01-06 | VN30F1M
VN30F2201    | 2022-01-07 | VN30F1M
VN30F2201    | 2022-01-10 | VN30F1M
VN30F2201    | 2022-01-18 | VN30F1M
VN30F2201    | 2022-01-19 | VN30F1M
VN30F2201    | 2022-01-20 | VN30F1M
VN30F2202    | 2022-01-21 | VN30F1M   ← rollover: Jan contract → Feb contract
VN30F2202    | 2022-01-24 | VN30F1M
VN30F2202    | 2022-01-25 | VN30F1M
```

---

## Understanding the Ticker Naming Convention

Real contract tickers follow the format: **`VN30F` + `YY` + `MM`**

```
VN30F 22 01  →  VN30 Futures, expiring January 2022
VN30F 22 02  →  VN30 Futures, expiring February 2022
VN30F 22 03  →  VN30 Futures, expiring March 2022
VN30F 22 06  →  VN30 Futures, expiring June 2022
```

At any point in time, **4 real contracts trade simultaneously** on Vietnam's exchange:

| futurecode | Meaning | Example on 2022-03-01 | Close price |
|---|---|---|---|
| `VN30F1M` | Front-month (nearest expiry) | VN30F2203 (Mar 2022) | 1515.60 |
| `VN30F2M` | Second month | VN30F2204 (Apr 2022) | 1512.50 |
| `VN30F1Q` | Front quarter (nearest quarter-end) | VN30F2206 (Jun 2022) | 1506.30 |
| `VN30F2Q` | Second quarter | VN30F2209 (Sep 2022) | 1502.20 |

**We always trade `VN30F1M`** (the front-month contract) because it has the highest trading volume and tightest bid-ask spread.

---

## Understanding Contract Rollover

Each monthly contract **expires** on the third Thursday of its expiry month. Before it expires, `futurecontractcode` switches the `VN30F1M` mapping to the next month's contract.

**Example: January → February 2022 rollover**

```
2022-01-18  →  VN30F2201  (still January contract)
2022-01-19  →  VN30F2201
2022-01-20  →  VN30F2201  (last day of Jan contract as front-month)
2022-01-21  →  VN30F2202  ← ROLLOVER: now February contract is front-month
2022-01-24  →  VN30F2202
2022-01-25  →  VN30F2202
```

The `futurecontractcode` table handles this automatically. By joining on it, our query always gets the correct front-month ticker for each date — no manual handling needed.

---

## The SQL Query We Use

From `database/query.py`:

```sql
SELECT c.datetime, c.tickersymbol, c.price
FROM quote.close c
JOIN quote.futurecontractcode fc
  ON c.datetime = fc.datetime AND fc.tickersymbol = c.tickersymbol
WHERE fc.futurecode = %s
  AND c.datetime BETWEEN %s AND %s
ORDER BY c.datetime
```

Parameters passed at runtime:
- `%s` #1 → `'VN30F1M'`
- `%s` #2 → `'2022-01-01'` (from_date)
- `%s` #3 → `'2023-12-31'` (to_date)

---

### Line-by-Line SQL Explanation

#### `SELECT c.datetime, c.tickersymbol, c.price`

We want 3 columns:
- `c.datetime` — the trading date
- `c.tickersymbol` — the real contract code on that day (e.g., `VN30F2201`)
- `c.price` — the closing price

The `c.` prefix means "from the `close` table" (we gave it the alias `c`).

---

#### `FROM quote.close c`

We read from the `quote.close` table. The `c` is an **alias** — a short nickname. Instead of typing `quote.close.datetime`, we write `c.datetime`.

```
FROM quote.close c
              └─ alias: we can now write c.datetime, c.price, etc.
```

---

#### `JOIN quote.futurecontractcode fc`

A **JOIN** combines two tables into one by matching rows across them.

Without the JOIN, `quote.close` would give us **all** contracts (VN30F2201, VN30F2202, VN30F2203, VN30F2206 on the same day). We need the JOIN to filter to just the front-month contract.

`fc` is the alias for `futurecontractcode`.

---

#### `ON c.datetime = fc.datetime AND fc.tickersymbol = c.tickersymbol`

This is the **join condition** — how the two tables are matched.

```
quote.close row          quote.futurecontractcode row
──────────────────       ──────────────────────────────
datetime = 2022-01-04    datetime = 2022-01-04
tickersymbol = VN30F2201 tickersymbol = VN30F2201  ← match!
price = 1558.50          futurecode = VN30F1M
```

A row from `close` is matched to a row in `futurecontractcode` only when **both** conditions are true:
- same date
- same ticker symbol

If a `close` row has no matching row in `futurecontractcode`, it is **dropped** from the result (INNER JOIN behavior). This is exactly what we want — it automatically filters out contracts that are not the front-month.

---

#### `WHERE fc.futurecode = %s`

After joining, we filter: only keep rows where `futurecode = 'VN30F1M'`.

This removes `VN30F1Q`, `VN30F2M`, `VN30F2Q` — we only want the front-month.

---

#### `AND c.datetime BETWEEN %s AND %s`

Filter by date range. `BETWEEN` is inclusive on both ends:
```sql
c.datetime BETWEEN '2022-01-01' AND '2023-12-31'
-- means: 2022-01-01 <= datetime <= 2023-12-31
```

`2022-01-01` is a holiday (New Year's Day), so the database simply has no row for it. The first result is `2022-01-04`.

---

#### `ORDER BY c.datetime`

Sort results **ascending by date** (oldest first). Without this, the database may return rows in any order.

---

### What the Query Produces

Running the query with `VN30F1M`, `2022-01-04`, `2022-01-25` produces:

```
datetime    | tickersymbol | price
------------+--------------+--------
2022-01-04  | VN30F2201    | 1558.50
2022-01-05  | VN30F2201    | 1549.00
2022-01-06  | VN30F2201    | 1545.10
2022-01-07  | VN30F2201    | 1539.60
2022-01-10  | VN30F2201    | 1513.10
2022-01-11  | VN30F2201    | 1497.20
2022-01-12  | VN30F2201    | 1499.90
2022-01-13  | VN30F2201    | 1522.10
2022-01-14  | VN30F2201    | 1530.90
2022-01-17  | VN30F2201    | 1515.50
2022-01-18  | VN30F2201    | 1482.50
2022-01-19  | VN30F2201    | 1482.00
2022-01-20  | VN30F2201    | 1492.60
2022-01-21  | VN30F2202    | 1498.90   ← rollover: ticker changes automatically
2022-01-24  | VN30F2202    | 1468.20
2022-01-25  | VN30F2202    | 1503.90
```

One row per trading day. The ticker changes on 2022-01-21 (rollover), but the query handles it transparently — you just see continuous daily prices.

---

## How Python Executes the Query

From `database/data_service.py`:

```python
import psycopg2
import pandas as pd
from database.query import CLOSE_QUERY

class DataService:
    def __init__(self):
        # Open connection to the database
        self.connection = psycopg2.connect(**db_params, connect_timeout=15)

    def get_close_price(self, from_date, to_date, contract):
        cursor = self.connection.cursor()

        # Execute the SQL with parameters
        cursor.execute(CLOSE_QUERY, (contract, from_date, to_date))

        # Fetch all rows as a list of tuples
        rows = list(cursor)
        cursor.close()

        # Convert to a pandas DataFrame
        df = pd.DataFrame(rows, columns=["datetime", "tickersymbol", "close"])
        df["close"] = df["close"].astype(float)
        df["datetime"] = pd.to_datetime(df["datetime"]).dt.date
        return df
```

### Step-by-step:

1. **`psycopg2.connect(**db_params)`** — Opens a TCP connection to the PostgreSQL server. `db_params` is a dict with host, port, database, user, password.

2. **`cursor = connection.cursor()`** — A cursor is like a "pen" that can send queries and receive results.

3. **`cursor.execute(CLOSE_QUERY, (contract, from_date, to_date))`** — Sends the SQL to the server with the 3 parameters substituted in for `%s`. **psycopg2 does the substitution safely** — this prevents SQL injection.

4. **`rows = list(cursor)`** — Fetches all result rows from the server into memory. Each row is a tuple: `(date, 'VN30F2201', Decimal('1558.50'))`.

5. **`pd.DataFrame(rows, columns=[...])`** — Converts the list of tuples into a pandas DataFrame (a table in Python).

6. **`.astype(float)`** — The database returns prices as `Decimal` objects. We convert to Python `float` for math operations.

7. **`.dt.date`** — Strips the time part from `datetime` objects (the database returns `datetime.datetime`, we just want `datetime.date`).

---

## What is SQL Injection (and Why We Use `%s`)

**Wrong way (dangerous):**
```python
query = f"SELECT * FROM quote.close WHERE tickersymbol = '{ticker}'"
# If ticker = "'; DROP TABLE quote.close; --"
# This would delete the entire table!
```

**Right way (safe — what we do):**
```python
cursor.execute("SELECT * FROM quote.close WHERE tickersymbol = %s", (ticker,))
# psycopg2 sanitizes the input. No injection possible.
```

The `%s` are **placeholders**. psycopg2 escapes the values before sending them to the database, so a malicious string cannot be interpreted as SQL commands.

---

## Database Init SQL (Minimal Reproducible Schema)

This is the SQL to recreate the two tables and insert the sample rows shown above. It represents only the structure we use — the real database has 38 tables and millions of rows.

```sql
-- ============================================================
-- Algotrade Database: Minimal Schema for VN30F1M Strategy
-- Tables: quote.close, quote.futurecontractcode
-- ============================================================

-- Create schema
CREATE SCHEMA IF NOT EXISTS quote;

-- ============================================================
-- Table 1: quote.close
-- Stores the daily closing price for every traded instrument.
-- ============================================================
CREATE TABLE IF NOT EXISTS quote.close (
    datetime      DATE           NOT NULL,
    tickersymbol  VARCHAR(11)    NOT NULL,
    price         NUMERIC(10, 2)
);

CREATE INDEX idx_close_ticker_date
    ON quote.close (tickersymbol, datetime);

-- ============================================================
-- Table 2: quote.futurecontractcode
-- Maps abstract future codes (VN30F1M) to real tickers (VN30F2201)
-- for each trading day. Handles contract rollovers automatically.
-- ============================================================
CREATE TABLE IF NOT EXISTS quote.futurecontractcode (
    tickersymbol  VARCHAR(11)    NOT NULL,
    datetime      DATE           NOT NULL,
    futurecode    VARCHAR(11)    NOT NULL
);

CREATE INDEX idx_fc_futurecode_date
    ON quote.futurecontractcode (futurecode, datetime);

-- ============================================================
-- Sample data: quote.close (VN30F, Jan-Feb 2022)
-- ============================================================
INSERT INTO quote.close (datetime, tickersymbol, price) VALUES
('2022-01-04', 'VN30F2201', 1558.50),
('2022-01-04', 'VN30F2202', 1555.40),
('2022-01-04', 'VN30F2203', 1555.90),
('2022-01-04', 'VN30F2206', 1555.00),
('2022-01-05', 'VN30F2201', 1549.00),
('2022-01-05', 'VN30F2202', 1547.00),
('2022-01-05', 'VN30F2203', 1548.00),
('2022-01-05', 'VN30F2206', 1545.50),
('2022-01-06', 'VN30F2201', 1545.10),
('2022-01-06', 'VN30F2202', 1543.00),
('2022-01-07', 'VN30F2201', 1539.60),
('2022-01-07', 'VN30F2202', 1526.00),
('2022-01-10', 'VN30F2201', 1513.10),
('2022-01-10', 'VN30F2202', 1516.80),
('2022-01-17', 'VN30F2201', 1515.50),
('2022-01-18', 'VN30F2201', 1482.50),
('2022-01-19', 'VN30F2201', 1482.00),
('2022-01-20', 'VN30F2201', 1492.60),
('2022-01-21', 'VN30F2202', 1498.90),
('2022-01-24', 'VN30F2202', 1468.20),
('2022-01-25', 'VN30F2202', 1503.90),
('2022-01-26', 'VN30F2202', 1519.00),
('2022-01-27', 'VN30F2202', 1512.00),
('2022-01-28', 'VN30F2202', 1528.00),
('2022-02-07', 'VN30F2202', 1532.80),
('2022-02-08', 'VN30F2202', 1535.50),
-- March 2022 snapshot (all 4 contracts)
('2022-03-01', 'VN30F2203', 1515.60),
('2022-03-01', 'VN30F2204', 1512.50),
('2022-03-01', 'VN30F2206', 1506.30),
('2022-03-01', 'VN30F2209', 1502.20);

-- ============================================================
-- Sample data: quote.futurecontractcode (VN30F1M, Jan-Mar 2022)
-- Shows rollover from VN30F2201 → VN30F2202 on 2022-01-21
-- and rollover from VN30F2202 → VN30F2203 around 2022-02-17
-- ============================================================
INSERT INTO quote.futurecontractcode (tickersymbol, datetime, futurecode) VALUES
-- January contract as front-month
('VN30F2201', '2022-01-04', 'VN30F1M'),
('VN30F2201', '2022-01-05', 'VN30F1M'),
('VN30F2201', '2022-01-06', 'VN30F1M'),
('VN30F2201', '2022-01-07', 'VN30F1M'),
('VN30F2201', '2022-01-10', 'VN30F1M'),
('VN30F2201', '2022-01-17', 'VN30F1M'),
('VN30F2201', '2022-01-18', 'VN30F1M'),
('VN30F2201', '2022-01-19', 'VN30F1M'),
('VN30F2201', '2022-01-20', 'VN30F1M'),
-- Rollover: February contract becomes front-month from 2022-01-21
('VN30F2202', '2022-01-21', 'VN30F1M'),
('VN30F2202', '2022-01-24', 'VN30F1M'),
('VN30F2202', '2022-01-25', 'VN30F1M'),
('VN30F2202', '2022-01-26', 'VN30F1M'),
('VN30F2202', '2022-01-27', 'VN30F1M'),
('VN30F2202', '2022-01-28', 'VN30F1M'),
('VN30F2202', '2022-02-07', 'VN30F1M'),
('VN30F2202', '2022-02-08', 'VN30F1M'),
-- March contract becomes front-month around 2022-02-17
('VN30F2203', '2022-03-01', 'VN30F1M'),
-- March: quarterly contracts
('VN30F2206', '2022-03-01', 'VN30F1Q'),
('VN30F2204', '2022-03-01', 'VN30F2M'),
('VN30F2209', '2022-03-01', 'VN30F2Q');
```

---

## All 4 futurecontractcode Types Explained

| futurecode | Full name | Meaning |
|---|---|---|
| `VN30F1M` | Front Month | The contract expiring soonest (highest volume, we use this) |
| `VN30F2M` | Second Month | The contract expiring second-soonest |
| `VN30F1Q` | Front Quarter | The contract expiring at the nearest quarter-end (Mar/Jun/Sep/Dec) |
| `VN30F2Q` | Second Quarter | The contract expiring at the second-nearest quarter-end |

On 2022-03-01, all 4 mapped to:
```
VN30F1M → VN30F2203  (March 2022, expiring this month)
VN30F2M → VN30F2204  (April 2022)
VN30F1Q → VN30F2206  (June 2022, nearest quarter-end)
VN30F2Q → VN30F2209  (September 2022)
```

---

## Why JOIN Instead of Just Filtering by Ticker?

You might wonder: why not just do `WHERE tickersymbol = 'VN30F2201'` for the whole year?

Because **VN30F1M does not always map to VN30F2201**. It changes every month:

```
Jan 2022:  VN30F1M → VN30F2201
Feb 2022:  VN30F1M → VN30F2202
Mar 2022:  VN30F1M → VN30F2203
Apr 2022:  VN30F1M → VN30F2204
...
```

If you hardcoded `VN30F2201`, you'd only get January 2022 data and miss the rest of the year. The JOIN approach automatically handles all rollovers for any date range you query.

---

## Connection Config

From `config/config.py`, the database connection is configured by reading the `.env` file:

```python
from dotenv import load_dotenv
import os

_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(_root, "..", ".env"))   # reads ProtoMarketMaker/.env

db_params = {
    "host":     os.getenv("HOST"),      # api.algotrade.vn
    "port":     os.getenv("PORT"),      # 5432
    "dbname":   os.getenv("DATABASE"),  # algotradeDB
    "user":     os.getenv("USER_DB"),   # cs408_2026
    "password": os.getenv("PASSWORD"),
}
```

The `.env` file (never committed to git):
```env
HOST=api.algotrade.vn
PORT=5432
DATABASE=algotradeDB
USER_DB=cs408_2026
PASSWORD=<secret>
```

---

## Summary

```
Database: algotradeDB (PostgreSQL 13.5 at api.algotrade.vn)

quote.close               quote.futurecontractcode
──────────────────        ──────────────────────────────
datetime  (DATE)          tickersymbol  (VARCHAR 11)
tickersymbol (VARCHAR 11) datetime      (DATE)
price     (NUMERIC)       futurecode    (VARCHAR 11)

6,431,886 total rows      8,757 rows
5,136 for VN30F*          2,233 for VN30F1M

Our query JOINs these two tables to get:
  → One row per trading day
  → Always the correct front-month contract
  → Price in VND index points
  → Rollovers handled automatically
```
