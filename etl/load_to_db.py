"""Initial (full) load of the star schema into SQLite.

Safe to run on every DAG run: if the warehouse is already loaded it does nothing, so rows added by
incremental_load.py are never erased. To rebuild from scratch use:  python etl/load_to_db.py --full
"""
import os
import sqlite3
import sys

import pandas as pd

TABLES = ["dim_customers", "dim_products", "dim_date", "fact_sales"]
FACT_COLS = ["InvoiceNo", "date_id", "InvoiceDate", "CustomerID", "StockCode",
             "Quantity", "UnitPrice", "LineTotal", "is_return"]


def is_loaded(db_path):
    if not os.path.exists(db_path):
        return False
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("SELECT COUNT(*) FROM etl_state")  # missing in the old schema -> rebuild once
        return conn.execute("SELECT COUNT(*) FROM fact_sales").fetchone()[0] > 0
    except sqlite3.Error:
        return False
    finally:
        conn.close()


def load(db_path, schema_path, data_dir, full=False):
    if is_loaded(db_path) and not full:
        print("Warehouse already loaded, skipping initial load (use --full to rebuild).")
        return False

    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = OFF")
    for t in ["etl_state"] + TABLES[::-1]:
        conn.execute(f"DROP TABLE IF EXISTS {t}")
    with open(schema_path, "r", encoding="utf-8") as f:
        conn.executescript(f.read())
    conn.execute("PRAGMA foreign_keys = ON")

    for table in TABLES:
        df = pd.read_csv(os.path.join(data_dir, f"{table}.csv"))
        if table == "dim_date":
            df["full_date"] = df["full_date"].astype(str).str[:10]
        if table == "fact_sales":
            df["is_return"] = df["is_return"].astype(int)
            df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"]).dt.strftime("%Y-%m-%d %H:%M:%S")
            df = df[FACT_COLS]
        df.to_sql(table, conn, if_exists="append", index=False)  # tables already exist with keys
        count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"Loaded {table}: {count} rows")

    max_dt = conn.execute("SELECT MAX(InvoiceDate) FROM fact_sales").fetchone()[0]
    conn.execute("INSERT OR REPLACE INTO etl_state(key, value) VALUES ('last_invoice_date', ?)", (max_dt,))
    conn.commit()
    conn.close()
    print("Watermark set to:", max_dt)
    return True


if __name__ == "__main__":
    load("sql/ecommerce.db", "sql/schema.sql", "data", full="--full" in sys.argv)
    print("Database ready at: sql/ecommerce.db")
