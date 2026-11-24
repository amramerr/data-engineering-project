import sqlite3
import pandas as pd

db_path = "sql/ecommerce.db"
queries_path = "sql/analytics_queries.sql"

conn = sqlite3.connect(db_path)

with open(queries_path, "r", encoding="utf-8") as f:
    raw_sql = f.read()

queries = [q.strip() for q in raw_sql.split(";") if q.strip()]

for idx, query in enumerate(queries, start=1):
    print(f"\n--- Query {idx} ---")
    result_df = pd.read_sql_query(query, conn)
    print(result_df.to_string(index=False))

conn.close()