import sqlite3
import pandas as pd

db_path = "sql/ecommerce.db"
schema_path = "sql/schema.sql"

conn = sqlite3.connect(db_path)

with open(schema_path, "r", encoding="utf-8") as f:
    conn.executescript(f.read())

tables = {
    "dim_customers": "data/dim_customers.csv",
    "dim_products": "data/dim_products.csv",
    "dim_date": "data/dim_date.csv",
    "fact_sales": "data/fact_sales.csv",
}

for table_name, csv_path in tables.items():
    df = pd.read_csv(csv_path)
    if table_name == "fact_sales" and "is_return" in df.columns:
        df["is_return"] = df["is_return"].astype(int)
    df.to_sql(table_name, conn, if_exists="replace", index=False)
    count = conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
    print(f"Loaded {table_name}: {count} rows")

conn.close()
print("Database ready at:", db_path)