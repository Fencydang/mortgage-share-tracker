"""
Data checks for data/tracker.db (CLAUDE.md section 9).

The expected numbers were computed from the October 2026 edition of the APRA
MADIS back-series on 18 Dec 2026. APRA revises past figures, so a later
edition can move some of them slightly.

Run from the project root, after src/02_build_db.py:
    python -m pytest
"""

import sqlite3
from pathlib import Path

import pytest

DB_FILE = Path(__file__).resolve().parent.parent / "data" / "tracker.db"

CBA_ABN = "48123123124"
MACQUARIE_ABN = "46008583542"

# Housing loans = owner-occupied + investment.
HOUSING_SQL = """
    SELECT f.abn, SUM(f.amount_m) AS housing_m
    FROM fact_balance f
    JOIN dim_measure m USING (measure_id)
    WHERE f.month_end = ?
      AND m.measure_name IN ('Loans to households: Housing: Owner-occupied',
                             'Loans to households: Housing: Investment')
    GROUP BY f.abn
"""


@pytest.fixture(scope="module")
def con():
    """Open the database once for all tests in this file."""
    if not DB_FILE.exists():
        pytest.fail("data/tracker.db not found: run python src/02_build_db.py first")
    connection = sqlite3.connect(DB_FILE)
    yield connection
    connection.close()


def housing_by_bank(con, month_end):
    """Return {abn: housing loans in AUD million} for one month."""
    return dict(con.execute(HOUSING_SQL, (month_end,)).fetchall())


# ---------- System totals ----------

@pytest.mark.parametrize("month_end, institutions, total_bn", [
    ("2019-03-31", 125, 1709.2),
    ("2026-10-31", 118, 2518.1),
])
def test_institutions_and_total_housing(con, month_end, institutions, total_bn):
    banks = housing_by_bank(con, month_end)
    assert len(banks) == institutions
    assert round(sum(banks.values()) / 1000, 1) == total_bn


# ---------- Bank figures ----------

@pytest.mark.parametrize("abn, amount_m, share_pct", [
    (CBA_ABN, 645263.4, 25.63),
    (MACQUARIE_ABN, 192792.0, 7.66),
])
def test_bank_housing_and_share_oct_2026(con, abn, amount_m, share_pct):
    banks = housing_by_bank(con, "2026-10-31")
    assert round(banks[abn], 1) == amount_m
    assert round(banks[abn] / sum(banks.values()) * 100, 2) == share_pct


# ---------- Shares add up ----------

def test_shares_sum_to_100_every_month_and_product(con):
    """For every month and product, bank shares add up to 100% (tolerance 0.01)."""
    rows = con.execute("""
        WITH product AS (
            SELECT f.month_end, f.abn, m.measure_name AS product, f.amount_m
            FROM fact_balance f JOIN dim_measure m USING (measure_id)
            WHERE m.measure_name IN ('Loans to households: Housing: Owner-occupied',
                                     'Loans to households: Housing: Investment',
                                     'Deposits by households')
            UNION ALL
            SELECT f.month_end, f.abn, 'Housing: Total', SUM(f.amount_m)
            FROM fact_balance f JOIN dim_measure m USING (measure_id)
            WHERE m.measure_name LIKE 'Loans to households: Housing:%'
            GROUP BY f.month_end, f.abn
        ),
        share AS (
            SELECT month_end, product,
                   100.0 * amount_m / SUM(amount_m) OVER (PARTITION BY month_end, product) AS share_pct
            FROM product
        )
        SELECT month_end, product, SUM(share_pct) AS total_pct
        FROM share
        GROUP BY month_end, product
    """).fetchall()
    assert len(rows) == 92 * 4  # 92 months x 4 products
    bad = [r for r in rows if abs(r[2] - 100) > 0.01]
    assert bad == []


# ---------- Table integrity ----------

def test_no_duplicate_fact_rows(con):
    duplicates = con.execute("""
        SELECT COUNT(*) FROM (
            SELECT month_end, abn, measure_id FROM fact_balance
            GROUP BY month_end, abn, measure_id HAVING COUNT(*) > 1
        )
    """).fetchone()[0]
    assert duplicates == 0


def test_no_broken_foreign_keys(con):
    assert con.execute("PRAGMA foreign_key_check").fetchall() == []


def test_four_major_banks(con):
    majors = con.execute("SELECT COUNT(*) FROM dim_bank WHERE bank_group = 'Major'").fetchone()[0]
    assert majors == 4


def test_rate_decisions_loaded(con):
    """404 decisions from 1990 to Dec 2026; the 4 legend rows of the RBA page are dropped."""
    count, first, last = con.execute(
        "SELECT COUNT(*), MIN(effective_date), MAX(effective_date) FROM rate_decision"
    ).fetchone()
    assert (count, first, last) == (404, "1990-01-23", "2026-12-09")


# ---------- External check ----------

def test_july_2019_close_to_apra_media_release(con):
    """APRA's July 2019 media release: owner-occupied 1,075.0 bn, investment 647.4 bn.

    The back-series gives 1,076.4 and 647.4 because APRA revised the data later.
    We accept a difference of up to 0.5% and report it in docs/methodology.md.
    """
    rows = dict(con.execute("""
        SELECT m.measure_name, SUM(f.amount_m) / 1000
        FROM fact_balance f JOIN dim_measure m USING (measure_id)
        WHERE f.month_end = '2019-07-31' AND m.measure_name LIKE 'Loans to households: Housing:%'
        GROUP BY m.measure_name
    """).fetchall())
    owner_occupied = rows["Loans to households: Housing: Owner-occupied"]
    investment = rows["Loans to households: Housing: Investment"]
    assert round(owner_occupied, 1) == 1076.4
    assert round(investment, 1) == 647.4
    assert abs(owner_occupied / 1075.0 - 1) < 0.005
    assert abs(investment / 647.4 - 1) < 0.005
