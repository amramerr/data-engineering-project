import pandas as pd

input_path = "data/data.csv"
output_path = "data/cleaned_retail.csv"

try:
    df = pd.read_csv(input_path)
except UnicodeDecodeError:
    df = pd.read_csv(input_path, encoding="ISO-8859-1")

print("Rows before cleaning:", len(df))

# 1. Remove exact duplicate rows
df = df.drop_duplicates()

# 2. Clean text columns
df["Description"] = df["Description"].fillna("Unknown Product").astype(str).str.strip()
df["Country"] = df["Country"].astype(str).str.strip()
df["StockCode"] = df["StockCode"].astype(str).str.strip()
df["InvoiceNo"] = df["InvoiceNo"].astype(str).str.strip()

# 3. Parse InvoiceDate to datetime
df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"], errors="coerce")
df = df.dropna(subset=["InvoiceDate"])

# 4. Handle missing CustomerID
df = df.dropna(subset=["CustomerID"])
df["CustomerID"] = df["CustomerID"].astype(int)

# 5. Validate numeric fields and add LineTotal
df["Quantity"] = pd.to_numeric(df["Quantity"], errors="coerce")
df["UnitPrice"] = pd.to_numeric(df["UnitPrice"], errors="coerce")
df = df.dropna(subset=["Quantity", "UnitPrice"])
df["LineTotal"] = df["Quantity"] * df["UnitPrice"]

# Save cleaned dataset
df.to_csv(output_path, index=False)

print("Rows after cleaning:", len(df))
print("Saved cleaned file to:", output_path)