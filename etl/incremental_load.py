import json
import os
import sqlite3
import pandas as pd

raw_path = "data/new_batch.csv"
db_path = "sql/ecommerce.db"
state_path = "data/load_state.json"

# 1. Get last loaded date from load_state.json or from database
if os.path.exists(state_path):
    with open(state_path, "r", encoding="utf-8") as f:
        state = json.load(f)
    last_date = pd.to_datetime(state.get("last_invoice_date"))
else:
    conn_init = sqlite3.connect(db_path)
    max_dt = conn_init.execute("SELECT MAX(InvoiceDate) FROM fact_sales").fetchone()[0]
    conn_init.close()
    last_date = pd.to_datetime(max_dt) if max_dt else pd.Timestamp.min

print("Last loaded date:", last_date)

# 2. Read raw data and keep only rows newer than last_date
try:
    df = pd.read_csv(raw_path)
except UnicodeDecodeError:
    df = pd.read_csv(raw_path, encoding="ISO-8859-1")

df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"], errors="coerce")
df = df.dropna(subset=["InvoiceDate"])

inc_df = df[df["InvoiceDate"] > last_date].copy()
print("New rows found:", len(inc_df))

if len(inc_df) == 0:
    new_watermark = last_date.strftime("%Y-%m-%d %H:%M:%S")
    with open(state_path, "w", encoding="utf-8") as f:
        json.dump({"last_invoice_date": new_watermark}, f, indent=2)
    print("No new rows to add. State saved at:", state_path)
    raise SystemExit(0)

# 3. Clean only the new rows
inc_df = inc_df.drop_duplicates()
inc_df["Description"] = inc_df["Description"].fillna("Unknown Product").astype(str).str.strip()
inc_df["Country"] = inc_df["Country"].astype(str).str.strip()
inc_df["StockCode"] = inc_df["StockCode"].astype(str).str.strip()
inc_df["InvoiceNo"] = inc_df["InvoiceNo"].astype(str).str.strip()
inc_df = inc_df.dropna(subset=["CustomerID"])
inc_df["CustomerID"] = inc_df["CustomerID"].astype(int)
inc_df["Quantity"] = pd.to_numeric(inc_df["Quantity"], errors="coerce")
inc_df["UnitPrice"] = pd.to_numeric(inc_df["UnitPrice"], errors="coerce")
inc_df = inc_df.dropna(subset=["Quantity", "UnitPrice"])
inc_df["LineTotal"] = inc_df["Quantity"] * inc_df["UnitPrice"]
inc_df["date_id"] = inc_df["InvoiceDate"].dt.strftime("%Y%m%d").astype(int)
inc_df["is_return"] = (inc_df["Quantity"] < 0).astype(int)

# 4. Add only new records to SQLite tables
conn = sqlite3.connect(db_path)

existing_customers = set(
    row[0] for row in conn.execute("SELECT CustomerID FROM dim_customers").fetchall()
)
new_customers = inc_df[~inc_df["CustomerID"].isin(existing_customers)][
    ["CustomerID", "Country"]
].drop_duplicates(subset=["CustomerID"])
if len(new_customers) > 0:
    new_customers.to_sql("dim_customers", conn, if_exists="append", index=False)

existing_products = set(
    row[0] for row in conn.execute("SELECT StockCode FROM dim_products").fetchall()
)
new_products = inc_df[~inc_df["StockCode"].isin(existing_products)][
    ["StockCode", "Description"]
].drop_duplicates(subset=["StockCode"])
if len(new_products) > 0:
    new_products.to_sql("dim_products", conn, if_exists="append", index=False)

existing_dates = set(
    row[0] for row in conn.execute("SELECT date_id FROM dim_date").fetchall()
)
new_date_ids = sorted(set(inc_df["date_id"]) - existing_dates)
if len(new_date_ids) > 0:
    new_dates = pd.DataFrame({"date_id": new_date_ids})
    new_dates["full_date"] = pd.to_datetime(new_dates["date_id"].astype(str), format="%Y%m%d")
    new_dates["year"] = new_dates["full_date"].dt.year
    new_dates["month"] = new_dates["full_date"].dt.month
    new_dates["month_name"] = new_dates["full_date"].dt.month_name()
    new_dates["day"] = new_dates["full_date"].dt.day
    new_dates["day_name"] = new_dates["full_date"].dt.day_name()
    new_dates["full_date"] = new_dates["full_date"].dt.strftime("%Y-%m-%d %H:%M:%S")
    new_dates = new_dates[
        ["date_id", "full_date", "year", "month", "month_name", "day", "day_name"]
    ]
    new_dates.to_sql("dim_date", conn, if_exists="append", index=False)

fact_cols = [
    "InvoiceNo",
    "date_id",
    "InvoiceDate",
    "CustomerID",
    "StockCode",
    "Quantity",
    "UnitPrice",
    "LineTotal",
    "is_return",
]
fact_inc = inc_df[fact_cols].copy()
fact_inc["InvoiceDate"] = fact_inc["InvoiceDate"].dt.strftime("%Y-%m-%d %H:%M:%S")
fact_inc.to_sql("fact_sales", conn, if_exists="append", index=False)

total_fact = conn.execute("SELECT COUNT(*) FROM fact_sales").fetchone()[0]
conn.close()

# 5. Save new latest date in load_state.json
new_watermark = inc_df["InvoiceDate"].max().strftime("%Y-%m-%d %H:%M:%S")
with open(state_path, "w", encoding="utf-8") as f:
    json.dump({"last_invoice_date": new_watermark}, f, indent=2)

print("Appended rows:", len(fact_inc))
print("Total fact_sales rows now:", total_fact)
print("New last loaded date:", new_watermark)