import os
import sqlite3

import pandas as pd
import pytest

import incremental_load
import load_to_db
import quality_checks
from build_star_schema import build_star
from cleaning import clean_retail

ROOT = os.path.join(os.path.dirname(__file__), "..")
COLS = ["InvoiceNo", "StockCode", "Description", "Quantity", "InvoiceDate", "UnitPrice", "CustomerID", "Country"]


def raw(rows):
    return pd.DataFrame(rows, columns=COLS)


BASE = [
    ["1001", "85123A", " HEART HOLDER ", 6, "12/1/2010 8:26", 2.55, 17850.0, "United Kingdom "],
    ["1001", "71053", "LANTERN", 2, "12/1/2010 8:26", 3.39, 17850.0, "United Kingdom"],
    ["1002", "22752", "BOXES", 1, "12/2/2010 9:00", 7.65, 13047.0, "France"],
    ["C1003", "22752", "BOXES", -1, "12/3/2010 9:00", 7.65, 13047.0, "France"],
]


def test_cleaning_rules():
    rows = BASE + [
        BASE[0],                                                      # exact duplicate
        ["1004", "POST", "POSTAGE", 1, "12/4/2010 9:00", 18.0, 13047.0, "France"],   # not a product
        ["1004", "M", "Manual", 1, "12/4/2010 9:00", 5.0, 13047.0, "France"],
        ["1005", "21212", "GUEST ITEM", 1, "12/4/2010 9:00", 1.0, None, "France"],   # guest, no CustomerID
        ["1006", "21213", "BAD DATE", 1, "not a date", 1.0, 13047.0, "France"],
        ["1007", "21214", None, 1, "12/5/2010 9:00", 1.0, 13047.0, "France"],
    ]
    out, stats = clean_retail(raw(rows))
    assert stats["rows_in"] == 10
    assert set(out["StockCode"]) == {"85123A", "71053", "22752", "21214"}
    assert out["CustomerID"].dtype.kind == "i"
    assert out.loc[out.StockCode == "85123A", "Description"].iloc[0] == "HEART HOLDER"   # trimmed
    assert out.loc[out.StockCode == "21214", "Description"].iloc[0] == "Unknown Product"
    assert (out["LineTotal"] == out["Quantity"] * out["UnitPrice"]).all()
    assert out["Country"].str.strip().eq(out["Country"]).all()


@pytest.fixture
def warehouse(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    cleaned, _ = clean_retail(raw(BASE))
    for name, frame in zip(["dim_customers", "dim_products", "dim_date", "fact_sales"], build_star(cleaned)):
        frame.to_csv(data / f"{name}.csv", index=False)
    db = str(tmp_path / "t.db")
    load_to_db.load(db, os.path.join(ROOT, "sql", "schema.sql"), str(data))
    return db, tmp_path


def count(db, table="fact_sales"):
    c = sqlite3.connect(db)
    n = c.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    c.close()
    return n


def write_batch(path, extra):
    raw(BASE + extra).to_csv(path, index=False)


NEW = [
    ["2001", "99999", "NEW PRODUCT", 3, "12/10/2011 10:00", 2.0, 99001.0, "Spain"],
    ["2001", "85123A", "HEART HOLDER", 1, "12/10/2011 10:00", 2.55, 99001.0, "Spain"],
    ["2002", "POST", "POSTAGE", 1, "12/10/2011 10:05", 18.0, 99001.0, "Spain"],
]


def test_star_schema_has_real_constraints(warehouse):
    db, _ = warehouse
    c = sqlite3.connect(db)
    assert len(c.execute("PRAGMA foreign_key_list(fact_sales)").fetchall()) == 3
    assert [r[1] for r in c.execute("PRAGMA table_info(dim_customers)") if r[5]] == ["CustomerID"]
    with pytest.raises(sqlite3.IntegrityError):
        c.execute("PRAGMA foreign_keys=ON")
        c.execute("INSERT INTO fact_sales(InvoiceNo,date_id,InvoiceDate,CustomerID,StockCode,Quantity,UnitPrice,LineTotal,is_return)"
                  " VALUES ('x',20990101,'2099-01-01 00:00:00',1,'nope',1,1,1,0)")
    c.close()


def test_incremental_appends_once_and_is_idempotent(warehouse):
    db, tmp = warehouse
    batch = str(tmp / "batch.csv")
    write_batch(batch, NEW)
    before = count(db)
    r1 = incremental_load.run(db, batch)
    assert r1["appended"] == 2                       # POST row is filtered out
    assert count(db) == before + 2
    r2 = incremental_load.run(db, batch)             # same batch again
    assert r2["appended"] == 0 and count(db) == before + 2
    # watermark rolled back (lost state / retry): still no duplicates
    c = sqlite3.connect(db)
    c.execute("UPDATE etl_state SET value='2010-01-01 00:00:00'")
    c.commit()
    c.close()
    incremental_load.run(db, batch)
    assert count(db) == before + 2
    assert all(ok for _, ok, _ in quality_checks.run_checks(db))


def test_guest_only_batch_does_not_crash(warehouse):
    db, tmp = warehouse
    batch = str(tmp / "guest.csv")
    write_batch(batch, [["3001", "55555", "GUEST", 1, "12/11/2011 10:00", 1.0, None, "Spain"]])
    before = count(db)
    r = incremental_load.run(db, batch)
    assert r["appended"] == 0 and count(db) == before
    # watermark still moved forward, so the row is not re-read forever
    c = sqlite3.connect(db)
    wm = c.execute("SELECT value FROM etl_state").fetchone()[0]
    c.close()
    assert wm == "2011-12-11 10:00:00"


def test_load_to_db_does_not_erase_incremental_rows(warehouse):
    db, tmp = warehouse
    batch = str(tmp / "batch.csv")
    write_batch(batch, NEW)
    incremental_load.run(db, batch)
    n = count(db)
    assert load_to_db.load(db, os.path.join(ROOT, "sql", "schema.sql"), str(tmp / "data")) is False
    assert count(db) == n


def test_missing_batch_file_is_skipped(warehouse):
    db, tmp = warehouse
    assert incremental_load.run(db, str(tmp / "nope.csv"))["skipped"] is True


def test_quality_checks_catch_a_duplicate(warehouse):
    db, _ = warehouse
    c = sqlite3.connect(db)
    # the UNIQUE key prevents this, so rebuild the table without it to prove the check works
    c.execute("DROP INDEX idx_fact_date")
    c.execute("ALTER TABLE fact_sales RENAME TO f_old")
    c.execute("CREATE TABLE fact_sales AS SELECT * FROM f_old")
    c.execute("INSERT INTO fact_sales SELECT * FROM f_old LIMIT 1")
    c.commit()
    c.close()
    failed = [n for n, ok, _ in quality_checks.run_checks(db) if not ok]
    assert any("duplicate" in n for n in failed)


def test_top_products_rank_by_net_units(warehouse):
    """A product that was sold and fully returned (22752: +1, -1) nets to 0 and must rank last."""
    db, _ = warehouse
    sql = open(os.path.join(ROOT, "sql", "analytics_queries.sql"), encoding="utf-8").read()
    query = [q for q in sql.split(";") if "net_units_sold" in q][0]
    c = sqlite3.connect(db)
    rows = c.execute(query).fetchall()
    c.close()
    assert [r[0] for r in rows] == ["85123A", "71053", "22752"]
    assert rows[-1][2] == 0
