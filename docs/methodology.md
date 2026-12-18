# Methodology

This page explains how the numbers in the dashboard are built: the data, the definitions, the known data issues and
the limits. Results describe what the data shows; they do not show that cash rate changes caused share changes.

## 1. Question and scope

**Question.** When the RBA cash rate moves, which Australian banks gain or lose share of ADI housing loans and of
household deposits?

**Scope.** APRA's monthly statistics cover the **domestic books of authorised deposit-taking institutions (ADIs)**:
banks, building societies and credit unions. They exclude non-bank lenders. All results are therefore
"share of ADI housing loans" or "share of ADI household deposits", **not** share of the whole mortgage market.
The figures come from regulatory returns and do not reconcile with banks' annual reports.

**Period.** March 2019 to October 2026, 92 month ends.

## 2. Data sources

| Source | File in `data/raw/` | How it was obtained |
|---|---|---|
| APRA, Monthly Authorised Deposit-taking Institution Statistics (MADIS), back-series March 2019 to October 2026 (released November 2026), sheet `Table 1`, AUD million | `apra_madis_back_series.xlsx` | Downloaded by `src/01_download.py` on 18 Dec 2026. The script finds the link whose file name contains `back-series`, because the URL changes every month. |
| Reserve Bank of Australia, cash rate target (decisions since 1990) | `rba_cash_rate_page.html`, `rba_cash_rate.csv` | The RBA website blocks scripted requests (HTTP 403), so the page was saved by hand from a browser on 18 Dec 2026. The script converts its table to CSV without changing values. |

Exact URLs and dates are in `data/raw/SOURCES.md`.

APRA data is licensed under [Creative Commons Attribution 3.0 Australia](https://creativecommons.org/licenses/by/3.0/au/).
Source: Australian Prudential Regulation Authority (APRA). APRA does not endorse this project.

## 3. Data model

SQLite star schema in `data/tracker.db`, built by `src/02_build_db.py` from `sql/schema.sql`.

| Table | Grain | Notes |
|---|---|---|
| `fact_balance` | bank × month × measure | APRA Table 1 unpivoted from 27 columns to long form; 301,989 rows |
| `dim_bank` | one row per ABN (146) | latest name, Major / Non-major, first and last month reported |
| `dim_measure` | one row per measure (27) | category `loan` (10), `deposit` (7) or `other` (10), assigned from the APRA name |
| `dim_date` | one row per month end (92) | year, month, Australian financial year (named by the year it ends: Oct 2026 is FY2027) |
| `rate_decision` | one row per RBA decision (404) | change in percentage points, cash rate target after the decision |

## 4. Definitions

| Term | Definition |
|---|---|
| Housing loans | `Loans to households: Housing: Owner-occupied` + `Loans to households: Housing: Investment` |
| Household deposits | `Deposits by households` |
| Share | Bank balance ÷ sum of the same balance over **all institutions reporting in that month** × 100. Computed with a window function (`sql/01_market_share.sql`), so entries and exits are handled month by month. |
| Major banks | Commonwealth Bank, Westpac, National Australia Bank, ANZ, identified by ABN. All other ADIs are Non-major. |
| Loan-to-deposit ratio | `Total residents loans and finance leases` ÷ `Total residents deposits` (`sql/04_loan_to_deposit.sql`) |
| pp | percentage points: the difference between two shares |

### Rate phases (`sql/02_rate_phases.sql`)

Phases are derived from `rate_decision`; no dates are typed in by hand.

1. For each month end, find the most recent decision with a **non-zero** change on or before that date.
2. If that change was **6 months or more** before the month end, the month is `holding`.
3. Otherwise the month takes the direction of that change: `cutting` (negative) or `hiking` (positive).
4. A phase is a run of consecutive months with the same label ("gaps and islands": `LAG` marks where the label
   changes, and a running sum of those marks gives `phase_id`).

This gives 9 phases between March 2019 and October 2026. The 6-month threshold for `holding` is a choice; a
different threshold would move phase boundaries by a few months. Phases 1 and 3 are only 2 to 3 months long.

### Share change by phase (`sql/03_share_change_by_phase.sql`)

- Share at the start of a phase is measured **at the end of the previous phase** (for the first phase: March 2019).
  This way the changes of all phases add up to the change over the whole period (checked: difference below 0.001 pp).
- A bank that is not reporting in a month counts as **0% share** in that month.
- Banks are ranked by change in pp within each phase and product with `RANK()`.

## 5. Data issues and how they are handled

| Issue | Handling |
|---|---|
| **Name changes.** 9 ABNs changed name (for example Suncorp-Metway Limited became Norfina Limited). | ABN is the key everywhere. `dim_bank` keeps the name from the last month reported. |
| **Entries and exits.** Counted by ABN, 28 institutions stop reporting before October 2026 and 21 start after March 2019. (Counted by name it would be 37 and 30, because each rename looks like one exit plus one entry.) Institutions per month range from 117 to 129. | Shares are always computed against the institutions reporting in that month. |
| **Mergers.** Some exits move a whole loan book to another ADI: Members Equity Bank (1.28% of housing loans, last month January 2022, into Bank of Queensland), Citigroup (0.41%, May 2022), Heritage Bank (0.40%, February 2023, into Heritage and People's Choice), Greater Bank (0.24%, February 2023, into Newcastle Greater Mutual Group), Qudos Mutual (0.20%, June 2025). | Not adjusted. These moves appear as large single-phase gains or losses and are listed on the dashboard so they are not read as customers switching. |
| **ANZ and Suncorp Bank.** Norfina (the former Suncorp Bank) still reports separately after ANZ bought it. | Each ABN is reported separately in v0.1. An ANZ group view is a v0.2 idea. |
| **Blank cells.** `Intra-group loans and finance leases`, `Intra-group deposits` and `Negotiable Certificates of Deposit` are blank for 2,621 bank-months each. The five measures used in the analysis have no blanks. | Blank means "not reported", which is different from 0, so blank cells are left out of `fact_balance` rather than stored as 0. |
| **RBA ranges.** In early 1990 the RBA published the target as a range (7 cells, for example "17.00 to 17.50") and two changes as ranges (for example "-1.00 to -1.50"). | Stored as the midpoint (17.25, -1.25). These dates are long before the analysis period. |
| **RBA page layout.** The saved table ends with 4 legend rows ("Legend:", "Cash rate decreased", ...), and column names contain non-breaking spaces. | Legend rows are dropped (they have no date); column names are cleaned. 404 decisions remain, from 23 Jan 1990 to 9 Dec 2026. |
| **Foreign bank branches.** Branches such as Agricultural Bank of China or Bank of America take almost no Australian deposits, so their loan-to-deposit ratio can be in the hundreds or thousands. 420 bank-months have no resident deposits. | Ratio left blank when deposits are 0. The dashboard shows the ratio only for the twelve largest housing lenders, where it is meaningful. |

## 6. Revisions and an external check

APRA revises past figures (sheet `Revisions` of the XLSX), so numbers from a later edition can differ slightly from
those quoted here.

External check, July 2019: APRA's media release at the time reported owner-occupied housing loans of
AUD 1,075.0 billion and investment housing loans of AUD 647.4 billion. The October 2026 back-series gives
**AUD 1,076.4 billion** and **AUD 647.4 billion** for the same month. Owner-occupied lending was revised up by
AUD 1.4 billion (+0.13%); investment lending is unchanged at one decimal place. The test suite accepts a difference
of up to 0.5%.

## 7. Checks (`tests/test_data.py`)

Run with `python -m pytest`. All 10 pass on the October 2026 edition.

- March 2019: 125 institutions; total ADI housing loans AUD 1,709.2 billion.
- October 2026: 118 institutions; total ADI housing loans AUD 2,518.1 billion.
- October 2026: Commonwealth Bank AUD 645,263.4 million (25.63%); Macquarie Bank AUD 192,792.0 million (7.66%).
- For every month and product, bank shares sum to 100% (tolerance 0.01).
- No duplicate (`month_end`, `abn`, `measure_id`) rows; no broken foreign keys; exactly four major banks;
  404 RBA decisions.
- July 2019 within 0.5% of the APRA media release (section 6).

During the build, the database was also reconciled to the source file: the total of each of the 27 measures in
`fact_balance` equals the total in the APRA XLSX.

## 8. Limits

- **Description, not causation.** The analysis lines up share changes with rate phases. It does not control for
  pricing, credit policy, broker channels, mergers or bank-specific events, so it cannot say why shares moved.
- **Balances, not flows.** Shares are of loan balances at month end. They mix new lending, repayments and
  refinancing, and do not show new-lending market share.
- **ADIs only.** Non-bank lenders are excluded, so a loss of ADI share can also be a loss to non-banks.
- **Mergers are not adjusted** (section 5).
- **One data edition.** Figures are from the October 2026 back-series and will move slightly with revisions.
- **Simple bank groups.** Only Major / Non-major; regional, mutual, foreign and digital groups are v0.2 ideas.
