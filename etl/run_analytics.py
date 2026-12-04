"""Run every query in sql/analytics_queries.sql and print the results.
Usage (from the project root):  python etl/run_analytics.py
Set DB_PATH to use another database file."""
import os
import sqlite3

import pandas as pd

DB_PATH = os.environ.get("DB_PATH", "sql/ecommerce.db")
QUERIES_PATH = "sql/analytics_queries.sql"


def main():
    with open(QUERIES_PATH, "r", encoding="utf-8") as f:
        raw_sql = f.read()
    queries = [q.strip() for q in raw_sql.split(";") if q.strip()]

    conn = sqlite3.connect(DB_PATH)
    try:
        for idx, query in enumerate(queries, start=1):
            print(f"\n--- Query {idx} ---")
            print(pd.read_sql_query(query, conn).to_string(index=False))
    finally:
        conn.close()


if __name__ == "__main__":
    main()
