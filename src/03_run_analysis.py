"""
Run the analysis SQL files in sql/ and save each result to data/output/ as CSV.

Convention: each file sql/NN_name.sql creates a view called "name"
(for example 01_market_share.sql creates the view market_share).
Files run in number order, because later views use earlier ones
(03_share_change_by_phase uses market_share and rate_phases).

Run from the project root, after src/02_build_db.py:
    python src/03_run_analysis.py
"""

import sqlite3
from pathlib import Path

import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
SQL_DIR = PROJECT_DIR / "sql"
DB_FILE = PROJECT_DIR / "data" / "tracker.db"
OUTPUT_DIR = PROJECT_DIR / "data" / "output"


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    # Analysis files start with a number; schema.sql does not, so it is skipped.
    sql_files = sorted(SQL_DIR.glob("[0-9][0-9]_*.sql"))

    with sqlite3.connect(DB_FILE) as con:
        for sql_file in sql_files:
            view_name = sql_file.stem.split("_", 1)[1]  # "01_market_share" -> "market_share"
            con.executescript(sql_file.read_text())      # (re)creates the view
            result = pd.read_sql(f"SELECT * FROM {view_name}", con)
            # 4 decimals is enough for shares in % and ratios, and keeps the files small.
            out_file = OUTPUT_DIR / f"{sql_file.stem}.csv"
            result.round(4).to_csv(out_file, index=False)
            print(f"{sql_file.name:30s} -> {out_file.name:30s} {len(result):>7,} rows")


if __name__ == "__main__":
    main()
