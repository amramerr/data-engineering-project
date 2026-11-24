# End-to-End Online Retail ETL & Incremental Pipeline

An end-to-end Data Engineering pipeline built for the Online Retail dataset using Apache Airflow, Docker Compose, Star Schema modeling, incremental loading, and SQL analytics.

## Key Analytical Highlights
- Total Orders: 18,536 | Total Units Sold: 5,165,886 | Net Sales: 8,887,208.89
- Top Market: United Kingdom (7,285,024.64 across 16,649 orders)
- Peak Seasonality: November 2011 (1,156,205.61)

## Warehouse Tables
- dim_customers: 4,372 rows
- dim_products: 3,684 rows
- dim_date: 305 rows
- fact_sales: 401,604 rows

## How to Run
1. docker compose up airflow-init
2. docker compose up -d
3. Open http://localhost:8080, unpause ecommerce_retail_etl_pipeline, and trigger the DAG
4. docker compose down
