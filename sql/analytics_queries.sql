-- 1. Total net sales and total orders (excluding returns)
SELECT
    COUNT(DISTINCT InvoiceNo) AS total_orders,
    SUM(Quantity) AS total_units_sold,
    ROUND(SUM(LineTotal), 2) AS net_sales
FROM fact_sales
WHERE is_return = 0;

-- 2. Top 10 countries by net sales
SELECT
    c.Country,
    ROUND(SUM(f.LineTotal), 2) AS net_sales,
    COUNT(DISTINCT f.InvoiceNo) AS orders_count
FROM fact_sales f
JOIN dim_customers c ON f.CustomerID = c.CustomerID
WHERE f.is_return = 0
GROUP BY c.Country
ORDER BY net_sales DESC
LIMIT 10;

-- 3. Monthly net sales trend
SELECT
    d.year,
    d.month,
    d.month_name,
    ROUND(SUM(f.LineTotal), 2) AS net_sales
FROM fact_sales f
JOIN dim_date d ON f.date_id = d.date_id
WHERE f.is_return = 0
GROUP BY d.year, d.month, d.month_name
ORDER BY d.year, d.month;

-- 4. Top 10 best-selling products by quantity
SELECT
    p.StockCode,
    p.Description,
    SUM(f.Quantity) AS units_sold,
    ROUND(SUM(f.LineTotal), 2) AS net_sales
FROM fact_sales f
JOIN dim_products p ON f.StockCode = p.StockCode
WHERE f.is_return = 0
GROUP BY p.StockCode, p.Description
ORDER BY units_sold DESC
LIMIT 10;