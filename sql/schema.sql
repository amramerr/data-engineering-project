CREATE TABLE IF NOT EXISTS dim_customers (
    CustomerID INTEGER PRIMARY KEY,
    Country TEXT
);

CREATE TABLE IF NOT EXISTS dim_products (
    StockCode TEXT PRIMARY KEY,
    Description TEXT
);

CREATE TABLE IF NOT EXISTS dim_date (
    date_id INTEGER PRIMARY KEY,
    full_date TEXT,
    year INTEGER,
    month INTEGER,
    month_name TEXT,
    day INTEGER,
    day_name TEXT
);

CREATE TABLE IF NOT EXISTS fact_sales (
    InvoiceNo TEXT,
    date_id INTEGER,
    InvoiceDate TEXT,
    CustomerID INTEGER,
    StockCode TEXT,
    Quantity INTEGER,
    UnitPrice REAL,
    LineTotal REAL,
    is_return INTEGER,
    FOREIGN KEY (date_id) REFERENCES dim_date(date_id),
    FOREIGN KEY (CustomerID) REFERENCES dim_customers(CustomerID),
    FOREIGN KEY (StockCode) REFERENCES dim_products(StockCode)
);