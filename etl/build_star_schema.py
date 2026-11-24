import pandas as pd

cleaned_path = "data/cleaned_retail.csv"
df = pd.read_csv(cleaned_path)
df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])

# 1. dim_customers
dim_customers = (
    df[["CustomerID", "Country"]]
    .drop_duplicates(subset=["CustomerID"])
    .sort_values("CustomerID")
    .reset_index(drop=True)
)

# 2. dim_products (keep first non-unknown description per StockCode)
dim_products = (
    df[["StockCode", "Description"]]
    .drop_duplicates(subset=["StockCode"], keep="first")
    .sort_values("StockCode")
    .reset_index(drop=True)
)

# 3. dim_date (unique dates)
unique_dates = pd.Series(df["InvoiceDate"].dt.date.unique()).sort_values().reset_index(drop=True)
dim_date = pd.DataFrame({"full_date": pd.to_datetime(unique_dates)})
dim_date["date_id"] = dim_date["full_date"].dt.strftime("%Y%m%d").astype(int)
dim_date["year"] = dim_date["full_date"].dt.year
dim_date["month"] = dim_date["full_date"].dt.month
dim_date["month_name"] = dim_date["full_date"].dt.month_name()
dim_date["day"] = dim_date["full_date"].dt.day
dim_date["day_name"] = dim_date["full_date"].dt.day_name()
dim_date = dim_date[["date_id", "full_date", "year", "month", "month_name", "day", "day_name"]]

# 4. fact_sales
fact_sales = df.copy()
fact_sales["date_id"] = fact_sales["InvoiceDate"].dt.strftime("%Y%m%d").astype(int)
fact_sales["is_return"] = fact_sales["Quantity"] < 0
fact_sales = fact_sales[
    ["InvoiceNo", "date_id", "InvoiceDate", "CustomerID", "StockCode", "Quantity", "UnitPrice", "LineTotal", "is_return"]
].reset_index(drop=True)

# Save Star Schema tables to data/
dim_customers.to_csv("data/dim_customers.csv", index=False)
dim_products.to_csv("data/dim_products.csv", index=False)
dim_date.to_csv("data/dim_date.csv", index=False)
fact_sales.to_csv("data/fact_sales.csv", index=False)

print("dim_customers rows:", len(dim_customers))
print("dim_products rows:", len(dim_products))
print("dim_date rows:", len(dim_date))
print("fact_sales rows:", len(fact_sales))
print("Return rows count:", int(fact_sales["is_return"].sum()))