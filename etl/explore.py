"""Quick look at the raw dataset: shape, column types, sample rows, missing values and duplicates.
Usage (from the project root):  python etl/explore.py"""
import pandas as pd

FILE_PATH = "data/data.csv"


def main():
    try:
        df = pd.read_csv(FILE_PATH)
    except UnicodeDecodeError:
        df = pd.read_csv(FILE_PATH, encoding="ISO-8859-1")

    print("Rows and columns:", df.shape)
    print("\nColumn names and types:")
    print(df.dtypes)
    print("\nFirst 5 rows:")
    print(df.head())
    print("\nMissing values per column:")
    print(df.isnull().sum())
    print("\nFully duplicated rows:")
    print(df.duplicated().sum())


if __name__ == "__main__":
    main()
