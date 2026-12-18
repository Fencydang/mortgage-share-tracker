# Mortgage Share Tracker: project instructions for Claude Code

This file is the project brief. Read it fully before doing anything. Build the project one milestone at a time and stop after each milestone.

## 1. Who you are working with

- The owner is a first-year Bachelor of Commerce (Finance and Data Science) student at the University of Sydney. She is new to Python, SQL and Git. She knows Excel and Power BI.
- This is her first GitHub portfolio project. She will be asked about it in internship interviews (Australian banks, funds, accounting and audit firms), so she must understand every part of it.
- Talk to her in Vietnamese, keep technical terms in English. Use simple, direct wording. Do not use metaphors. Use "•" for bullets in chat, not "-".
- Guide one step per message and always say which milestone and step she is on (for example "M2, bước 2/4").
- After each new SQL query or Python script, explain in 3 to 5 bullets what it does and why.
- Everything inside the repo (README, code comments, dashboard text) is in English, because recruiters in Australia will read it.

## 2. Business problem

**Question:** When the RBA cash rate moves, which Australian banks gain or lose market share in housing loans and household deposits?

**Persona:** a strategy analyst at a mid-size Australian bank (use Bendigo and Adelaide Bank as the example, about 2.5% of ADI housing loans).

**Decision supported:** which segment the bank should defend or target next: owner-occupied housing loans, investment housing loans, or household deposits.

The project must end with 3 short, evidence-based recommendations for this persona. Focus on the decision, not on the tools.

## 3. Data (real, public)

### 3.1 APRA Monthly Authorised Deposit-taking Institution Statistics (MADIS)

- Page: https://www.apra.gov.au/monthly-authorised-deposit-taking-institution-statistics
- File to use: the back-series XLSX. Its URL changes every month, so find the link on the page whose file name contains `back-series`. On 18 Dec 2026 it was:
  `https://www.apra.gov.au/system/files/2026-11/Monthly%20authorised%20deposit-taking%20institution%20statistics%20back-series%20March%202019%20-%20October%202026_0.xlsx`
- Sheet `Table 1`, header on row 2, values in AUD million. One row per institution per month. 11,476 rows in the October 2026 edition, March 2019 to October 2026, 118 to 128 institutions per month.
- Columns: `Period`, `ABN`, `Institution Name`, then 27 balance-sheet measures. The ones this project needs:
  - `Loans to households: Housing: Owner-occupied`
  - `Loans to households: Housing: Investment`
  - `Total residents loans and finance leases`
  - `Deposits by households`
  - `Total residents deposits`
- Licence: Creative Commons Attribution 3.0 Australia. Attribute APRA in the README and on the dashboard. Do not suggest APRA endorses the project.

### 3.2 RBA cash rate target

- Page: https://www.rba.gov.au/statistics/cash-rate/
- One HTML table, readable with `pandas.read_html`. Columns: `Effective Date`, `Change % points`, `Cash rate target %`. About 408 rows back to 1990, including meetings with no change.

### 3.3 Known data issues (already checked on 18 Dec 2026)

- **Use ABN as the bank key, not the name.** 9 ABNs changed name during the period (for example Suncorp-Metway Limited became Norfina Limited). `dim_bank` keeps the latest name.
- **Institutions enter and exit.** 37 institutions stop reporting before the latest month and 30 start after the first month (mergers, new licences, exits). Market share must always be calculated against the institutions reporting in that month.
- **Scope.** MADIS covers the domestic books of ADIs only. It does not reconcile with annual reports and it excludes non-bank lenders. Always say "share of ADI housing loans", not "share of the mortgage market".
- **ANZ and Suncorp Bank.** Norfina (the former Suncorp Bank) still reports separately after ANZ bought it. v0.1 reports each ABN separately and states this in the methodology.
- **Revisions.** APRA revises past figures (sheet `Revisions`). The numbers in section 9 can move slightly in later editions.

## 4. Data model (SQLite, file `data/tracker.db`)

Star schema, kept small:

| Table | Grain | Columns |
|---|---|---|
| `dim_bank` | one row per ABN | `abn` (PK), `bank_name` (latest name), `bank_group` (`Major` for CBA, Westpac, NAB, ANZ; otherwise `Non-major`), `first_month`, `last_month` |
| `dim_measure` | one row per measure | `measure_id` (PK), `measure_name`, `category` (`loan`, `deposit`, `other`) |
| `dim_date` | one row per month end | `month_end` (PK), `year`, `month`, `fin_year` (Australian financial year, ends 30 June) |
| `fact_balance` | bank × month × measure | `month_end`, `abn`, `measure_id`, `amount_m` |
| `rate_decision` | one row per RBA decision | `effective_date` (PK), `change_pp`, `cash_rate_target` |

`fact_balance` is the unpivoted (long) form of `Table 1`.

## 5. Analysis (written as real SQL files, not only pandas)

SQL is a required skill to show. Each analysis is one `.sql` file with a header comment that states the question it answers.

1. `sql/01_market_share.sql`: monthly share of ADI housing loans (owner-occupied, investment, total) and of household deposits, per bank. Use a window function for the system total.
2. `sql/02_rate_phases.sql`: derive rate phases from `rate_decision` (a phase is a run of months where the last non-zero change has the same direction: `cutting`, `hiking`, or `holding` after 6 months without a change). Derive them from the data, do not hard-code dates.
3. `sql/03_share_change_by_phase.sql`: for each bank and each phase, share at the start, share at the end, change in percentage points. Rank winners and losers per phase.
4. `sql/04_loan_to_deposit.sql`: total resident loans divided by total resident deposits per bank per month, as a simple funding indicator.

Early signal already seen in the data (to verify, not to copy into the README unchecked): Macquarie Bank's share of ADI housing loans rose from about 2.1% (March 2019) to about 7.7% (October 2026), while Westpac's fell from about 23.9% to about 20.2%.

## 6. Dashboard

- A static HTML dashboard at `docs/index.html`, built by a Python script with Plotly, so it can be served by GitHub Pages as a live demo with no server.
- Three views:
  1. **Overview:** system housing loans over time, share of the top 8 banks, cash rate line with rate phases shaded.
  2. **Bank profile:** pick a bank; show its share in owner-occupied, investment and household deposits, and its loan-to-deposit ratio.
  3. **Rate phases:** for each phase, which banks gained and lost the most share (percentage points).
- Each view has one sentence above the chart that states the insight. End the page with the 3 recommendations for the persona.
- Footer: data sources, APRA attribution, latest data month, link to the repo.

## 7. Repository structure

```
mortgage-share-tracker/
├─ CLAUDE.md                  this file
├─ README.md                  business problem, key findings, data model, how to run, limits
├─ requirements.txt
├─ .gitignore                 ignore data/tracker.db, __pycache__, .venv
├─ data/raw/                  downloaded XLSX and cash-rate CSV (commit them, with source and date)
├─ src/
│  ├─ 01_download.py          get the two sources into data/raw/
│  ├─ 02_build_db.py          clean, unpivot, load into SQLite
│  ├─ 03_run_analysis.py      run the sql/ files, save results to data/output/
│  └─ 04_build_dashboard.py   build docs/index.html
├─ sql/                       schema.sql and the four analysis files
├─ tests/test_data.py         the checks in section 9
├─ docs/index.html            dashboard (GitHub Pages)
├─ docs/methodology.md        definitions, scope, data issues, limits
└─ learning-log.md            written by the owner, never by Claude
```

## 8. Milestones (stop after each one)

| Milestone | Output | Commit message example |
|---|---|---|
| M1 Setup | folder structure, `.gitignore`, `requirements.txt`, virtual environment, `git init`, raw data downloaded | `Set up project and download APRA and RBA data` |
| M2 Database | `sql/schema.sql`, `src/02_build_db.py`, `tests/test_data.py` passing | `Build SQLite star schema from MADIS` |
| M3 Analysis | the four SQL files, results in `data/output/`, a short list of findings | `Add market share and rate phase analysis` |
| M4 Dashboard | `docs/index.html` | `Add Plotly dashboard` |
| M5 Publish | `README.md`, `docs/methodology.md`, push to GitHub, GitHub Pages on, live link in README | `Add README, methodology and live demo link` |

At the end of each milestone:
1. Summarise what was built and how to check it herself.
2. Explain the Git commands used (`git status`, `git add`, `git commit`, `git push`) the first few times. She runs or approves each commit herself so the history is hers.
3. Remind her to write her own entry in `learning-log.md` (date, what she learned, what confused her).
4. Wait for her to say continue.

## 9. Checks that must pass (computed from the October 2026 back-series on 18 Dec 2026)

- March 2019: 125 institutions; total ADI housing loans (owner-occupied + investment) = AUD 1,709.2 billion.
- October 2026: 118 institutions; total ADI housing loans = AUD 2,518.1 billion.
- October 2026: Commonwealth Bank housing loans = AUD 645,263.4 million, share 25.63%; Macquarie Bank = AUD 192,792.0 million, share 7.66%.
- For every month and product, bank shares sum to 100% (tolerance 0.01).
- No duplicate (`month_end`, `abn`, `measure_id`) rows in `fact_balance`.
- External check: APRA's media release for July 2019 reported owner-occupied housing loans of AUD 1,075.0 billion and investment housing loans of AUD 647.4 billion. The October 2026 back-series gives 1,076.4 and 647.4 for the same month, so owner-occupied was revised by about 0.1%. Report differences like this in the methodology, do not hide them.

## 10. Rules

- Keep the code simple enough for a beginner to read: short scripts, clear names, comments that explain why.
- Tools: Python (pandas, openpyxl, lxml, plotly), SQLite, pytest. No other frameworks in v0.1.
- Write findings modestly. Describe what the data shows; do not claim that rate changes caused the share changes.
- No investment advice and no buy or sell statements about bank shares.
- No personal data, API keys or account numbers in the repo.
- The README has a short "How this was built" section that states honestly that the project was built with Claude Code assistance and that the owner checked the numbers and wrote the learning log.
- Never write `learning-log.md` for her.

## 11. Out of scope for v0.1 (ideas for v0.2)

- Finer bank groups (regional, foreign, mutual, digital).
- ANZ group view that adds Norfina to ANZ.
- Business lending and other measures.
- Monthly automatic refresh with GitHub Actions.
- A Power BI version of the dashboard.
