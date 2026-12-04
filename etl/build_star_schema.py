import pandas as pd


def build_star(df):
    """Split the cleaned table into 3 dimensions and 1 fact table."""
    df = df.copy()
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])

    dim_customers = (
        df[["CustomerID", "Country"]]
        .drop_duplicates(subset=["CustomerID"])
        .sort_values("CustomerID")
        .reset_index(drop=True)
    )

    dim_products = (
        df[["StockCode", "Description"]]
        .drop_duplicates(subset=["StockCode"], keep="first")
        .sort_values("StockCode")
        .reset_index(drop=True)
    )

    unique_dates = pd.Series(df["InvoiceDate"].dt.date.unique()).sort_values().reset_index(drop=True)
    dim_date = pd.DataFrame({"full_date": pd.to_datetime(unique_dates)})
    dim_date["date_id"] = dim_date["full_date"].dt.strftime("%Y%m%d").astype(int)
    dim_date["year"] = dim_date["full_date"].dt.year
    dim_date["month"] = dim_date["full_date"].dt.month
    dim_date["month_name"] = dim_date["full_date"].dt.month_name()
    dim_date["day"] = dim_date["full_date"].dt.day
    dim_date["day_name"] = dim_date["full_date"].dt.day_name()
    dim_date = dim_date[["date_id", "full_date", "year", "month", "month_name", "day", "day_name"]]

    fact_sales = df.copy()
    fact_sales["date_id"] = fact_sales["InvoiceDate"].dt.strftime("%Y%m%d").astype(int)
    fact_sales["is_return"] = fact_sales["Quantity"] < 0
    fact_sales = fact_sales[
        ["InvoiceNo", "date_id", "InvoiceDate", "CustomerID", "StockCode", "Quantity", "UnitPrice", "LineTotal", "is_return"]
    ].reset_index(drop=True)
    return dim_customers, dim_products, dim_date, fact_sales


if __name__ == "__main__":
    df = pd.read_csv("data/cleaned_retail.csv")
    dim_customers, dim_products, dim_date, fact_sales = build_star(df)

    dim_customers.to_csv("data/dim_customers.csv", index=False)
    dim_products.to_csv("data/dim_products.csv", index=False)
    dim_date.to_csv("data/dim_date.csv", index=False)
    fact_sales.to_csv("data/fact_sales.csv", index=False)

    print("dim_customers rows:", len(dim_customers))
    print("dim_products rows:", len(dim_products))
    print("dim_date rows:", len(dim_date))
    print("fact_sales rows:", len(fact_sales))
    print("Return rows count:", int(fact_sales["is_return"].sum()))
