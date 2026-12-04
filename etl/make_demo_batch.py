"""Create a demo batch for the incremental load: data/new_batch.csv = the raw data + 3 rows dated after
the last loaded day. Then run:  python etl/incremental_load.py   (twice: first appends 3 rows, then 0).
Usage (from the project root):  python etl/make_demo_batch.py"""
import pandas as pd

RAW_PATH = "data/data.csv"
BATCH_PATH = "data/new_batch.csv"


def main():
    try:
        df = pd.read_csv(RAW_PATH)
    except UnicodeDecodeError:
        df = pd.read_csv(RAW_PATH, encoding="ISO-8859-1")

    # take 3 sample rows and give them a newer InvoiceDate and a new InvoiceNo
    sample = df.tail(3).copy()
    sample["InvoiceNo"] = "999999"
    sample["InvoiceDate"] = "12/10/2011 10:00"

    combined = pd.concat([df, sample], ignore_index=True)
    combined.to_csv(BATCH_PATH, index=False)
    print("Created demo batch with 3 extra rows:", BATCH_PATH)
    print("Original rows:", len(df), "| Batch rows:", len(combined))


if __name__ == "__main__":
    main()
