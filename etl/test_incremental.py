import pandas as pd

raw_path = "data/data.csv"
test_batch_path = "data/new_batch.csv"

try:
    df = pd.read_csv(raw_path)
except UnicodeDecodeError:
    df = pd.read_csv(raw_path, encoding="ISO-8859-1")

# Take 3 sample rows and set a newer InvoiceDate + new InvoiceNo
sample = df.tail(3).copy()
sample["InvoiceNo"] = "999999"
sample["InvoiceDate"] = "12/10/2011 10:00"

# Combine original data + 3 new rows into a test batch file
combined = pd.concat([df, sample], ignore_index=True)
combined.to_csv(test_batch_path, index=False)

print("Created test file with 3 extra rows:", test_batch_path)
print("Original rows:", len(df), "| Test file rows:", len(combined))