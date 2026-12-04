-- Definitions: gross sales = value of sale lines (is_return = 0). Returns = value of return lines (negative).
-- Net sales = gross sales + returns.

-- 1. Gross sales, returns, net sales and orders
SELECT
    COUNT(DISTINCT CASE WHEN is_return = 0 THEN InvoiceNo END) AS total_orders,
    SUM(CASE WHEN is_return = 0 THEN Quantity ELSE 0 END) AS total_units_sold,
    ROUND(SUM(CASE WHEN is_return = 0 THEN LineTotal ELSE 0 END), 2) AS gross_sales,
    ROUND(SUM(CASE WHEN is_return = 1 THEN LineTotal ELSE 0 END), 2) AS returns_value,
    ROUND(SUM(LineTotal), 2) AS net_sales
FROM fact_sales;

-- 2. Top 10 countries by net sales (after returns)
SELECT
    c.Country,
    ROUND(SUM(f.LineTotal), 2) AS net_sales,
    COUNT(DISTINCT CASE WHEN f.is_return = 0 THEN f.InvoiceNo END) AS orders_count
FROM fact_sales f
JOIN dim_customers c ON f.CustomerID = c.CustomerID
GROUP BY c.Country
ORDER BY net_sales DESC
LIMIT 10;

-- 3. Monthly gross and net sales trend
SELECT
    d.year,
    d.month,
    d.month_name,
    ROUND(SUM(CASE WHEN f.is_return = 0 THEN f.LineTotal ELSE 0 END), 2) AS gross_sales,
    ROUND(SUM(f.LineTotal), 2) AS net_sales
FROM fact_sales f
JOIN dim_date d ON f.date_id = d.date_id
GROUP BY d.year, d.month, d.month_name
ORDER BY d.year, d.month;

-- 4. Top 10 best-selling products by units sold (sale lines only)
SELECT
    p.StockCode,
    p.Description,
    SUM(f.Quantity) AS units_sold,
    ROUND(SUM(f.LineTotal), 2) AS gross_sales
FROM fact_sales f
JOIN dim_products p ON f.StockCode = p.StockCode
WHERE f.is_return = 0
GROUP BY p.StockCode, p.Description
ORDER BY units_sold DESC
LIMIT 10;
