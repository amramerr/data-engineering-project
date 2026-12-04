-- Real constraints: this file is executed by etl/load_to_db.py and tables are filled with INSERTs,
-- so the keys below exist in the database.
PRAGMA foreign_keys = ON;

CREATE TABLE dim_customers (
    CustomerID INTEGER PRIMARY KEY,
    Country TEXT NOT NULL
);

CREATE TABLE dim_products (
    StockCode TEXT PRIMARY KEY,
    Description TEXT
);

CREATE TABLE dim_date (
    date_id INTEGER PRIMARY KEY,
    full_date TEXT NOT NULL,
    year INTEGER NOT NULL,
    month INTEGER NOT NULL,
    month_name TEXT NOT NULL,
    day INTEGER NOT NULL,
    day_name TEXT NOT NULL
);

CREATE TABLE fact_sales (
    sales_id INTEGER PRIMARY KEY AUTOINCREMENT,
    InvoiceNo TEXT NOT NULL,
    date_id INTEGER NOT NULL,
    InvoiceDate TEXT NOT NULL,
    CustomerID INTEGER NOT NULL,
    StockCode TEXT NOT NULL,
    Quantity INTEGER NOT NULL,
    UnitPrice REAL NOT NULL,
    LineTotal REAL NOT NULL,
    is_return INTEGER NOT NULL CHECK (is_return IN (0, 1)),
    FOREIGN KEY (date_id) REFERENCES dim_date(date_id),
    FOREIGN KEY (CustomerID) REFERENCES dim_customers(CustomerID),
    FOREIGN KEY (StockCode) REFERENCES dim_products(StockCode),
    -- grain: one row per invoice line; re-loading the same line is ignored, never duplicated
    UNIQUE (InvoiceNo, StockCode, Quantity, UnitPrice, InvoiceDate, CustomerID)
);

CREATE INDEX idx_fact_date ON fact_sales(date_id);
CREATE INDEX idx_fact_customer ON fact_sales(CustomerID);
CREATE INDEX idx_fact_product ON fact_sales(StockCode);

-- watermark for the incremental load (changes in the same transaction as the appended rows)
CREATE TABLE etl_state (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
