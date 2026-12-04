"""Data quality checks on the warehouse. Exits with code 1 if any check fails (so Airflow marks the task failed)."""
import os
import sqlite3
import sys

from cleaning import PSEUDO_CODES


def _one(conn, sql, *args):
    return conn.execute(sql, args).fetchone()[0]


def run_checks(db_path):
    conn = sqlite3.connect(db_path)
    results = []

    def check(name, ok, detail=""):
        results.append((name, bool(ok), detail))

    for t in ["dim_customers", "dim_products", "dim_date", "fact_sales"]:
        n = _one(conn, f"SELECT COUNT(*) FROM {t}")
        check(f"{t} is not empty", n > 0, f"{n} rows")

    # constraints really exist in the database
    pk = {t: [r[1] for r in conn.execute(f"PRAGMA table_info({t})") if r[5]] for t in
          ["dim_customers", "dim_products", "dim_date", "fact_sales"]}
    check("primary keys exist on all 4 tables", all(pk.values()), str(pk))
    fks = conn.execute("PRAGMA foreign_key_list(fact_sales)").fetchall()
    check("fact_sales has 3 foreign keys", len(fks) == 3, f"{len(fks)} found")

    check("integrity_check ok", _one(conn, "PRAGMA integrity_check") == "ok")
    orphans = len(conn.execute("PRAGMA foreign_key_check").fetchall())
    check("no orphan foreign keys", orphans == 0, f"{orphans} orphans")

    dups = _one(conn, "SELECT COUNT(*) FROM (SELECT 1 FROM fact_sales GROUP BY InvoiceNo, StockCode, Quantity, "
                      "UnitPrice, InvoiceDate, CustomerID HAVING COUNT(*) > 1)")
    check("no duplicate fact rows (grain)", dups == 0, f"{dups} duplicated keys")

    nulls = _one(conn, "SELECT COUNT(*) FROM fact_sales WHERE InvoiceNo IS NULL OR CustomerID IS NULL "
                       "OR StockCode IS NULL OR date_id IS NULL")
    check("no NULL keys in fact_sales", nulls == 0, f"{nulls} rows")

    bad_total = _one(conn, "SELECT COUNT(*) FROM fact_sales WHERE ABS(LineTotal - Quantity * UnitPrice) > 0.005")
    check("LineTotal = Quantity x UnitPrice", bad_total == 0, f"{bad_total} rows differ")

    bad_flag = _one(conn, "SELECT COUNT(*) FROM fact_sales WHERE is_return <> (Quantity < 0)")
    check("is_return matches Quantity sign", bad_flag == 0, f"{bad_flag} rows")

    neg_price = _one(conn, "SELECT COUNT(*) FROM fact_sales WHERE UnitPrice < 0")
    check("no negative unit prices", neg_price == 0, f"{neg_price} rows")

    marks = ",".join("?" * len(PSEUDO_CODES))
    pseudo = _one(conn, f"SELECT COUNT(*) FROM dim_products WHERE UPPER(StockCode) IN ({marks})", *PSEUDO_CODES)
    check("no non-product codes (POST, M, D, ...) in dim_products", pseudo == 0, f"{pseudo} found")

    gross, ret, net = conn.execute(
        "SELECT SUM(CASE WHEN is_return=0 THEN LineTotal ELSE 0 END), "
        "SUM(CASE WHEN is_return=1 THEN LineTotal ELSE 0 END), SUM(LineTotal) FROM fact_sales").fetchone()
    check("gross + returns = net", abs((gross + ret) - net) < 0.01,
          f"gross {gross:,.2f} + returns {ret:,.2f} = net {net:,.2f}")

    wm = conn.execute("SELECT value FROM etl_state WHERE key='last_invoice_date'").fetchone()
    mx = _one(conn, "SELECT MAX(InvoiceDate) FROM fact_sales")
    check("watermark is not behind the data", wm is not None and wm[0] >= mx, f"watermark {wm[0] if wm else None}, max date {mx}")
    conn.close()
    return results


if __name__ == "__main__":
    res = run_checks(os.environ.get("DB_PATH", "sql/ecommerce.db"))
    for name, ok, detail in res:
        print(("PASS  " if ok else "FAIL  ") + name + (f"  [{detail}]" if detail else ""))
    failed = [r for r in res if not r[1]]
    print(f"\n{len(res) - len(failed)}/{len(res)} checks passed")
    sys.exit(1 if failed else 0)
