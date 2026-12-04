import pandas as pd
from cleaning import clean_retail

input_path = "data/data.csv"
output_path = "data/cleaned_retail.csv"

try:
    df = pd.read_csv(input_path)
except UnicodeDecodeError:
    df = pd.read_csv(input_path, encoding="ISO-8859-1")

print("Rows before cleaning:", len(df))

df, stats = clean_retail(df)

print("After removing exact duplicates:", stats["after_exact_duplicates"])
print("After basic cleaning (dates, guests, numbers):", stats["after_basic_cleaning"])
print("After removing non-product codes (POST, M, D, ...):", stats["after_pseudo_codes"])
print("Rows after cleaning:", len(df))

df.to_csv(output_path, index=False)
print("Saved cleaned file to:", output_path)
