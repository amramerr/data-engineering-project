"""Incremental load: append only rows newer than the watermark.

- The watermark lives in the etl_state table, in the same database and the same transaction as the
  appended rows, so a crash can never leave rows loaded without the watermark moving (or the reverse).
- Rows are inserted with INSERT OR IGNORE against the UNIQUE grain key, so re-running (or re-reading a
  batch from an older date) never creates duplicates.
- New rows go through the same cleaning rules as the full load (etl/cleaning.py).
"""
import os
import sqlite3

import pandas as pd

from cleaning import clean_retail

FACT_COLS = ["InvoiceNo", "date_id", "InvoiceDate", "CustomerID", "StockCode",
             "Quantity", "UnitPrice", "LineTotal", "is_return"]


def _rows(df, cols):
    return df[cols].astype(object).values.tolist()


def run(db_path, batch_path):
    if not os.path.exists(batch_path):
        print(f"No batch file at {batch_path}, nothing to load.")
        return {"appended": 0, "skipped": True}

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")

    row = conn.execute("SELECT value FROM etl_state WHERE key='last_invoice_date'").fetchone()
    if row is None:
        row = conn.execute("SELECT MAX(InvoiceDate) FROM fact_sales").fetchone()
    last_date = pd.to_datetime(row[0]) if row and row[0] else pd.Timestamp.min
    print("Last loaded date:", last_date)

    try:
        raw = pd.read_csv(batch_path)
    except UnicodeDecodeError:
        raw = pd.read_csv(batch_path, encoding="ISO-8859-1")
    raw["InvoiceDate"] = pd.to_datetime(raw["InvoiceDate"], errors="coerce")
    raw = raw.dropna(subset=["InvoiceDate"])

    # >= (not >) so rows sharing the watermark second are not missed; duplicates are ignored by the DB
    candidates = raw[raw["InvoiceDate"] >= last_date]
    print("Rows at or after watermark:", len(candidates))

    if len(candidates) == 0:
        conn.close()
        print("Appended rows: 0")
        return {"appended": 0, "skipped": False}

    new_mark = candidates["InvoiceDate"].max()
    inc, stats = clean_retail(candidates)
    print("After cleaning:", len(inc), "(guest rows and non-product codes removed)")

    appended = 0
    with conn:  # one transaction: all inserts + watermark, or nothing
        if len(inc) > 0:
            inc["date_id"] = inc["InvoiceDate"].dt.strftime("%Y%m%d").astype(int)
            inc["is_return"] = (inc["Quantity"] < 0).astype(int)

            custs = inc[["CustomerID", "Country"]].drop_duplicates(subset=["CustomerID"])
            conn.executemany("INSERT OR IGNORE INTO dim_customers(CustomerID, Country) VALUES (?, ?)",
                             _rows(custs, ["CustomerID", "Country"]))
            prods = inc[["StockCode", "Description"]].drop_duplicates(subset=["StockCode"])
            conn.executemany("INSERT OR IGNORE INTO dim_products(StockCode, Description) VALUES (?, ?)",
                             _rows(prods, ["StockCode", "Description"]))

            d = pd.DataFrame({"full_date": pd.to_datetime(sorted(inc["InvoiceDate"].dt.normalize().unique()))})
            d["date_id"] = d["full_date"].dt.strftime("%Y%m%d").astype(int)
            d["year"], d["month"], d["day"] = d["full_date"].dt.year, d["full_date"].dt.month, d["full_date"].dt.day
            d["month_name"], d["day_name"] = d["full_date"].dt.month_name(), d["full_date"].dt.day_name()
            d["full_date"] = d["full_date"].dt.strftime("%Y-%m-%d")
            conn.executemany(
                "INSERT OR IGNORE INTO dim_date(date_id, full_date, year, month, month_name, day, day_name) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                _rows(d, ["date_id", "full_date", "year", "month", "month_name", "day", "day_name"]))

            fact = inc.copy()
            fact["InvoiceDate"] = fact["InvoiceDate"].dt.strftime("%Y-%m-%d %H:%M:%S")
            before = conn.total_changes
            conn.executemany(
                f"INSERT OR IGNORE INTO fact_sales({', '.join(FACT_COLS)}) VALUES ({', '.join('?' * len(FACT_COLS))})",
                _rows(fact, FACT_COLS))
            appended = conn.total_changes - before

        conn.execute("INSERT OR REPLACE INTO etl_state(key, value) VALUES ('last_invoice_date', ?)",
                     (new_mark.strftime("%Y-%m-%d %H:%M:%S"),))

    total = conn.execute("SELECT COUNT(*) FROM fact_sales").fetchone()[0]
    conn.close()
    print("Appended rows:", appended)
    print("Total fact_sales rows now:", total)
    print("New last loaded date:", new_mark)
    return {"appended": appended, "skipped": False, "total": total}


if __name__ == "__main__":
    run(os.environ.get("DB_PATH", "sql/ecommerce.db"), os.environ.get("NEW_BATCH_PATH", "data/new_batch.csv"))
