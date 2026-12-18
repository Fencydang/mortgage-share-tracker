"""
Build the SQLite database data/tracker.db from the raw files in data/raw/.

Steps:
1. Create the tables from sql/schema.sql (old tables are dropped first).
2. APRA MADIS Table 1: build dim_bank, dim_measure, dim_date, and unpivot
   the 27 measure columns into fact_balance (one row per bank x month x measure).
3. RBA cash rate: clean the table and load it into rate_decision.

Run from the project root:
    python src/02_build_db.py
"""

import sqlite3
from pathlib import Path

import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
APRA_FILE = PROJECT_DIR / "data" / "raw" / "apra_madis_back_series.xlsx"
RBA_FILE = PROJECT_DIR / "data" / "raw" / "rba_cash_rate.csv"
SCHEMA_FILE = PROJECT_DIR / "sql" / "schema.sql"
DB_FILE = PROJECT_DIR / "data" / "tracker.db"

# The four major banks, by ABN (not by name, which can change).
MAJOR_BANK_ABNS = {
    "48123123124",  # Commonwealth Bank of Australia
    "33007457141",  # Westpac Banking Corporation
    "12004044937",  # National Australia Bank Limited
    "11005357522",  # Australia and New Zealand Banking Group Limited
}


# ---------- APRA ----------

def read_apra():
    """Read APRA Table 1 (header on row 2) and store ABN as 11-character text."""
    apra = pd.read_excel(APRA_FILE, sheet_name="Table 1", header=1)
    apra["ABN"] = apra["ABN"].astype("int64").astype(str).str.zfill(11)
    return apra


def build_dim_bank(apra):
    """One row per ABN, with the latest name and the first and last month reported."""
    apra = apra.sort_values("Period")
    banks = apra.groupby("ABN").agg(
        bank_name=("Institution Name", "last"),  # sorted by Period, so "last" = latest name
        first_month=("Period", "min"),
        last_month=("Period", "max"),
    ).reset_index().rename(columns={"ABN": "abn"})
    banks["bank_group"] = banks["abn"].map(
        lambda abn: "Major" if abn in MAJOR_BANK_ABNS else "Non-major"
    )
    for col in ["first_month", "last_month"]:
        banks[col] = banks[col].dt.strftime("%Y-%m-%d")
    return banks[["abn", "bank_name", "bank_group", "first_month", "last_month"]]


def measure_category(name):
    """Group a measure as loan, deposit or other, using its APRA name."""
    if name.startswith("Loans to") or name in (
        "Total residents loans and finance leases",
        "Intra-group loans and finance leases",
    ):
        return "loan"
    if name.startswith("Deposits by") or name in (
        "Total residents deposits",
        "Intra-group deposits",
    ):
        return "deposit"
    return "other"


def build_dim_measure(apra):
    """One row per measure column (all columns after Period, ABN and Institution Name)."""
    names = list(apra.columns[3:])
    return pd.DataFrame({
        "measure_id": range(1, len(names) + 1),  # same order as the APRA file
        "measure_name": names,
        "category": [measure_category(n) for n in names],
    })


def build_dim_date(apra):
    """One row per month end, with the Australian financial year (ends 30 June)."""
    months = pd.Series(sorted(apra["Period"].unique()))
    dates = pd.DataFrame({
        "month_end": months.dt.strftime("%Y-%m-%d"),
        "year": months.dt.year,
        "month": months.dt.month,
    })
    # July to December belong to the financial year that ends next June.
    dates["fin_year"] = dates["year"] + (dates["month"] >= 7).astype(int)
    return dates


def build_fact_balance(apra, dim_measure):
    """Unpivot the measure columns from wide (27 columns) to long (one row per measure)."""
    long = apra.melt(
        id_vars=["Period", "ABN"],
        value_vars=list(dim_measure["measure_name"]),
        var_name="measure_name",
        value_name="amount_m",
    )
    # Blank means "not reported", which is different from 0, so drop those rows.
    long = long.dropna(subset=["amount_m"])
    long = long.merge(dim_measure[["measure_id", "measure_name"]], on="measure_name")
    long["month_end"] = long["Period"].dt.strftime("%Y-%m-%d")
    long = long.rename(columns={"ABN": "abn"})
    return long[["month_end", "abn", "measure_id", "amount_m"]]


# ---------- RBA ----------

def parse_rate(text):
    """Turn RBA text into a number: '+0.25' -> 0.25, '17.00 to 17.50' -> 17.25 (midpoint)."""
    text = str(text).replace("+", "").strip()
    if " to " in text:
        low, high = text.split(" to ")
        return (float(low) + float(high)) / 2
    return float(text)


def build_rate_decision():
    """Clean the RBA table: drop the legend rows at the bottom and convert text to numbers."""
    rba = pd.read_csv(RBA_FILE)
    # Column names on the RBA page use non-breaking spaces (\xa0); make them normal.
    rba.columns = [c.replace("\xa0", " ") for c in rba.columns]
    dates = pd.to_datetime(rba["Effective Date"], format="%d %b %Y", errors="coerce")
    rba = rba[dates.notna()].copy()  # the legend rows have no date
    return pd.DataFrame({
        "effective_date": dates[dates.notna()].dt.strftime("%Y-%m-%d"),
        "change_pp": rba["Change% points"].map(parse_rate),
        "cash_rate_target": rba["Cash rate target %"].map(parse_rate),
    }).sort_values("effective_date")


# ---------- Load ----------

def main():
    apra = read_apra()
    dim_bank = build_dim_bank(apra)
    dim_measure = build_dim_measure(apra)
    dim_date = build_dim_date(apra)
    fact_balance = build_fact_balance(apra, dim_measure)
    rate_decision = build_rate_decision()

    with sqlite3.connect(DB_FILE) as con:
        # SQLite only checks foreign keys when this is switched on.
        con.execute("PRAGMA foreign_keys = ON")
        con.executescript(SCHEMA_FILE.read_text())
        # Dimension tables first, because fact_balance refers to them.
        tables = {
            "dim_bank": dim_bank,
            "dim_measure": dim_measure,
            "dim_date": dim_date,
            "fact_balance": fact_balance,
            "rate_decision": rate_decision,
        }
        for name, table in tables.items():
            # "append" keeps the tables (and their constraints) made by schema.sql.
            table.to_sql(name, con, if_exists="append", index=False)
            print(f"{name:14s} {len(table):>8,} rows")

    print(f"Saved {DB_FILE.relative_to(PROJECT_DIR)}")


if __name__ == "__main__":
    main()
