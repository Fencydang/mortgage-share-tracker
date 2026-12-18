# Mortgage Share Tracker

**When the RBA cash rate moves, which Australian banks gain or lose share of housing loans and household deposits?**

**Live dashboard:** https://fencydang.github.io/mortgage-share-tracker/

Monthly APRA data for every authorised deposit-taking institution (ADI), March 2019 to October 2026, compared with
nine RBA cash rate phases derived from the data. Built with Python, SQL (SQLite) and Plotly.

## Business problem

**Persona:** a strategy analyst at Bendigo and Adelaide Bank, a mid-size bank with about 2.5% of ADI housing loans.

**Decision supported:** which segment the bank should defend or target next: owner-occupied housing loans,
investment housing loans, or household deposits.

## Key findings

All shares are of ADI balances (domestic books of banks, building societies and credit unions; non-bank lenders
excluded). They describe what the data shows, not what caused it.

1. **Macquarie gained share in every rate phase.** Its share of ADI housing loans rose from 2.1% to 7.7% and its
   share of household deposits from 1.1% to 6.8%. It gained housing share in all 9 phases, whether the RBA was
   cutting, holding or hiking.
2. **Westpac lost share in 8 of 9 phases.** Housing share fell from 23.9% to 20.2%, with the largest fall in
   investment lending (28.5% to 20.9%).
3. **The four major banks lost ground, most of all in investment lending.** Their share of housing loans fell from
   78.9% to 73.1%, and of investment housing loans from 84.2% to 76.2%.
4. **Some big moves are mergers, not customers switching.** For example ME Bank (1.3% of housing loans) left the
   data in January 2022 as it was folded into Bank of Queensland.
5. **Bendigo peaked in May 2022.** Its housing share rose from 2.37% to 2.86%, then fell to 2.55% by October 2026.
   The steepest fall is in investment lending (2.47% to 1.82%); owner-occupied held up better (3.05% to 2.90%).

## Recommendations for Bendigo and Adelaide Bank

1. **Defend owner-occupied housing first.** It is 77% of Bendigo's housing book and its most stable segment:
   down 0.14 pp since May 2022, against 0.66 pp in investment lending.
2. **Protect the household deposit base that funds it.** Bendigo's household deposits equal 0.81 times its
   housing loans, the highest of the eight largest housing lenders, but its deposit share fell from 3.15% to
   2.87% while Macquarie's rose from 2.79% to 6.81%.
3. **Treat investment lending as a selective target, not a bet on the rate cycle.** Bendigo's investment share
   fell in cutting, holding and hiking phases alike, and across banks share gains did not follow the rate
   direction. A push into investment lending needs evidence this data does not cover (pricing, credit risk,
   distribution).

## Data

| Source | Use |
|---|---|
| [APRA Monthly Authorised Deposit-taking Institution Statistics](https://www.apra.gov.au/monthly-authorised-deposit-taking-institution-statistics), back-series March 2019 to October 2026 | Balances by institution and month (AUD million) |
| [RBA cash rate target](https://www.rba.gov.au/statistics/cash-rate/) | 404 decisions since 1990, used to derive rate phases |

Raw files are committed in `data/raw/` with their source and download date in `data/raw/SOURCES.md`.
Source: Australian Prudential Regulation Authority (APRA), licensed under
[Creative Commons Attribution 3.0 Australia](https://creativecommons.org/licenses/by/3.0/au/).
APRA does not endorse this project.

## Data model

SQLite star schema (`sql/schema.sql`), built from the raw files by `src/02_build_db.py`:

```
                 dim_bank (abn, bank_name, bank_group, first_month, last_month)
                        |
dim_date (month_end) -- fact_balance (month_end, abn, measure_id, amount_m) -- dim_measure (measure_id, measure_name, category)

rate_decision (effective_date, change_pp, cash_rate_target)   joined by date to derive rate phases
```

`fact_balance` is APRA Table 1 unpivoted from 27 measure columns to one row per bank, month and measure
(301,989 rows). ABN is the bank key, because 9 institutions changed name during the period.

The analysis is written as SQL files, one question per file, each creating a view:

| File | Question |
|---|---|
| `sql/01_market_share.sql` | Monthly share of each bank in owner-occupied, investment and total housing loans, and household deposits (window function for the system total) |
| `sql/02_rate_phases.sql` | Cutting, hiking or holding phases derived from RBA decisions ("gaps and islands") |
| `sql/03_share_change_by_phase.sql` | Share change in percentage points per bank and phase, with winners and losers ranked |
| `sql/04_loan_to_deposit.sql` | Loan-to-deposit ratio per bank and month |

Results are saved in `data/output/`. Definitions, data issues and checks are in
[docs/methodology.md](docs/methodology.md).

## How to run

Requires Python 3.10 or later.

```bash
git clone https://github.com/Fencydang/mortgage-share-tracker.git
cd mortgage-share-tracker
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python src/01_download.py        # APRA file; RBA page must be saved by hand (the script explains how)
python src/02_build_db.py        # build data/tracker.db
python -m pytest                 # 10 data checks
python src/03_run_analysis.py    # run sql/ files, save data/output/*.csv
python src/04_build_dashboard.py # build docs/index.html
```

To view the dashboard locally: `python3 -m http.server 8000 --directory docs`, then open http://localhost:8000.

## Repository structure

```
data/raw/        source files as downloaded, with SOURCES.md
data/output/     analysis results (CSV) and findings.md
sql/             schema.sql and the four analysis queries
src/             01_download, 02_build_db, 03_run_analysis, 04_build_dashboard
tests/           data checks (pytest)
docs/            dashboard (index.html, served by GitHub Pages) and methodology.md
learning-log.md  what I learned at each milestone
```

## Limits

- Share of **ADI** balances only; non-bank lenders are excluded, so this is not the whole mortgage market.
- Balances at month end, not new lending; they mix new loans, repayments and refinancing.
- Describes how shares moved during rate phases; it does not explain why.
- Mergers are not adjusted, and Norfina (former Suncorp Bank) is shown separately from ANZ.
- APRA revises past data, so later editions can differ slightly.

## How this was built

I built this project with Claude Code (an AI coding assistant) as a guided learning project. Claude Code wrote
most of the code and SQL with me, one milestone at a time, and explained each step. I ran the scripts, checked the
numbers against the source data and the checks in `tests/`, and made or approved each commit. `learning-log.md` was drafted
with Claude Code at each milestone and is being reviewed and rewritten by me.

This project is for learning and portfolio purposes. It is not investment advice and makes no statement about
buying or selling bank shares.
