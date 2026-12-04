# End-to-End Online Retail ETL & Incremental Pipeline

An end-to-end Data Engineering pipeline built for the Online Retail dataset using Apache Airflow, Docker Compose, Star Schema modeling, incremental loading, data quality checks, and SQL analytics.

## Key Analytical Highlights
- Total Orders: 18,405 | Total Units Sold: 5,155,358
- Gross Sales (value of sale lines): 8,736,675.79
- Returns: -471,750.71 (8,506 return lines)
- Net Sales (gross sales minus returns): 8,264,925.08
- Top 10 products are ranked by net units (sales minus returns), so orders cancelled right after being placed do not rank
- Top Market: United Kingdom (net 6,801,993.73 across 16,581 orders)
- Peak Seasonality: November 2011 (net 1,112,565.12)

## Warehouse Tables
- dim_customers: 4,363 rows
- dim_products: 3,676 rows
- dim_date: 305 rows
- fact_sales: 399,687 rows (one row per invoice line)

Primary keys, foreign keys and indexes are created from `sql/schema.sql`. `fact_sales` has a UNIQUE key on the line grain, so loading the same line twice is ignored.

## Pipeline (Airflow DAG `ecommerce_retail_etl_pipeline`, daily)
1. `transform_raw_data`: cleaning rules in `etl/cleaning.py` (541,909 raw rows -> 536,641 after exact duplicates -> 401,604 after dates, guest rows and bad numbers -> 399,687 after removing non-product codes and duplicate lines)
2. `build_star_schema`
3. `load_to_sqlite`: initial load, only when the warehouse is empty (`--full` rebuilds)
4. `incremental_load`: appends rows newer than the watermark (`etl_state` table), in one transaction, idempotent
5. `quality_checks`: 16 checks, fails the run on any problem
6. `run_analytics_queries`
7. `export_metrics`: writes `docs/metrics.json` for the showcase page

## How to Run
With Docker (the Airflow login `admin` / `admin` is a demo credential for a local container only, not a real account; change it for any shared setup):
1. docker compose up airflow-init
2. docker compose up -d
3. Open http://localhost:8080, unpause ecommerce_retail_etl_pipeline, and trigger the DAG
4. docker compose down

Without Docker (from the project folder):
```
pip install -r requirements.txt
python etl/transform.py
python etl/build_star_schema.py
python etl/load_to_db.py --full
python etl/quality_checks.py
python etl/export_metrics.py
python -m pytest tests
```

Incremental demo: `python etl/make_demo_batch.py` creates `data/new_batch.csv` (3 new rows), then run `python etl/incremental_load.py` twice. First run appends 3 rows, second run appends 0.

## Known limitations
- Rows without CustomerID (guest checkouts) are dropped, so the warehouse covers identified customers only.
- Lines that are identical on invoice, product, quantity, price, time and customer are treated as one line.
- The incremental source is a CSV file (`data/new_batch.csv`), not a live system.
- December 2011 is a partial month (the data ends on 2011-12-09), so its monthly total is low and is not a real drop.
- 33 lines have a unit price of 0 (free samples or adjustments). They are kept: they add units but no sales value.
- 8 customers appear under more than one country. Country sales use the country stored on the customer row (the first one seen).
- 210 stock codes have more than one description in the raw data. The product dimension keeps one description per code.
- 241 lines (4 customers) have the country "Unspecified". They are kept and shown as their own country value.
- Returns are matched to sales only by the sign of the quantity. A return is not linked to the original invoice.
