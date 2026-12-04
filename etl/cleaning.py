"""Shared cleaning rules. Used by transform.py (full load) and incremental_load.py (new batches),
so both paths apply exactly the same logic."""
import pandas as pd

# Codes in the Online Retail data that are fees / adjustments / samples, not real products.
PSEUDO_CODES = {
    "POST", "M", "D", "DOT", "CRUK", "C2", "BANK CHARGES", "AMAZONFEE",
    "PADS", "S", "B", "DCGSSBOY", "DCGSSGIRL", "GIFT", "TEST001", "TEST002",
}

# One fact row = one invoice line. These columns define the grain (and the UNIQUE key in the DB).
GRAIN = ["InvoiceNo", "StockCode", "Quantity", "UnitPrice", "InvoiceDate", "CustomerID"]


def clean_retail(df):
    """Return (cleaned_df, stats). stats shows how many rows each rule removed."""
    stats = {"rows_in": len(df)}
    df = df.copy()

    df = df.drop_duplicates()
    stats["after_exact_duplicates"] = len(df)

    df["Description"] = df["Description"].fillna("Unknown Product").astype(str).str.strip()
    df["Country"] = df["Country"].astype(str).str.strip()
    df["StockCode"] = df["StockCode"].astype(str).str.strip()
    df["InvoiceNo"] = df["InvoiceNo"].astype(str).str.strip()

    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"], errors="coerce")
    df = df.dropna(subset=["InvoiceDate"])

    # guest checkouts have no CustomerID: dropped (documented limitation)
    df = df.dropna(subset=["CustomerID"])
    df["CustomerID"] = df["CustomerID"].astype(int)

    df["Quantity"] = pd.to_numeric(df["Quantity"], errors="coerce")
    df["UnitPrice"] = pd.to_numeric(df["UnitPrice"], errors="coerce")
    df = df.dropna(subset=["Quantity", "UnitPrice"])
    df["LineTotal"] = df["Quantity"] * df["UnitPrice"]
    stats["after_basic_cleaning"] = len(df)

    df = df[~df["StockCode"].str.upper().isin(PSEUDO_CODES)]
    stats["after_pseudo_codes"] = len(df)

    df = df.drop_duplicates(subset=GRAIN, keep="first")
    stats["rows_out"] = len(df)
    return df.reset_index(drop=True), stats
