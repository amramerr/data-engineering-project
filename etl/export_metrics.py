"""Export dashboard numbers from the warehouse to docs/metrics.json.
Uses only the Python standard library. Run from the project root:
    python etl/export_metrics.py
"""
import json, sqlite3, os
from datetime import datetime, timezone

DB = os.environ.get("DB_PATH", "sql/ecommerce.db")
OUT = os.environ.get("METRICS_OUT", "docs/metrics.json")

def main():
    c = sqlite3.connect(DB)
    q = lambda s: c.execute(s).fetchall()
    orders, units, gross = q("SELECT COUNT(DISTINCT InvoiceNo), SUM(Quantity), SUM(LineTotal) FROM fact_sales WHERE is_return = 0")[0]
    returns_value = q("SELECT COALESCE(SUM(LineTotal), 0) FROM fact_sales WHERE is_return = 1")[0][0]
    net = gross + returns_value  # net sales = gross sales + returns (returns are negative)
    first, last, returns = q("SELECT MIN(InvoiceDate), MAX(InvoiceDate), SUM(is_return) FROM fact_sales")[0]
    m = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "data_range": [first, last],
        "kpis": {
            "gross_sales": round(gross, 2), "returns_value": round(returns_value, 2),
            "net_sales": round(net, 2), "orders": orders, "units_sold": units, "return_lines": returns,
            "fact_rows": q("SELECT COUNT(*) FROM fact_sales")[0][0],
            "customers": q("SELECT COUNT(*) FROM dim_customers")[0][0],
            "products": q("SELECT COUNT(*) FROM dim_products")[0][0],
            "dates": q("SELECT COUNT(*) FROM dim_date")[0][0],
        },
        "definitions": "gross_sales = value of sale lines; returns_value = value of return lines (negative); net_sales = gross_sales + returns_value; products are ranked by net units (sales minus returns)",
        "monthly": [{"month": r[0], "gross_sales": round(r[1], 2), "net_sales": round(r[2], 2)} for r in q(
            "SELECT d.year || '-' || substr('0' || d.month, -2), "
            "SUM(CASE WHEN f.is_return = 0 THEN f.LineTotal ELSE 0 END), SUM(f.LineTotal) FROM fact_sales f "
            "JOIN dim_date d USING(date_id) GROUP BY 1 ORDER BY 1")],
        "countries": [{"country": r[0], "net_sales": round(r[1], 2), "orders": r[2]} for r in q(
            "SELECT c.Country, SUM(f.LineTotal), COUNT(DISTINCT CASE WHEN f.is_return = 0 THEN f.InvoiceNo END) FROM fact_sales f "
            "JOIN dim_customers c USING(CustomerID) GROUP BY 1 ORDER BY 2 DESC LIMIT 10")],
        "products": [{"name": (r[0] or "").strip(), "units": r[1], "net_sales": round(r[2], 2)} for r in q(
            "SELECT p.Description, SUM(f.Quantity), SUM(f.LineTotal) FROM fact_sales f "
            "JOIN dim_products p USING(StockCode) GROUP BY p.StockCode ORDER BY 2 DESC LIMIT 10")],
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(m, f, indent=2)
    print(f"wrote {OUT} ({m['kpis']['orders']} orders, gross {m['kpis']['gross_sales']}, net {m['kpis']['net_sales']})")

if __name__ == "__main__":
    main()
