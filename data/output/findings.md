# M3 findings (draft)

Source: APRA MADIS back-series, October 2026 edition (March 2019 to October 2026), and RBA cash rate decisions.
All shares are **shares of ADI housing loans or ADI household deposits** (domestic books of authorised
deposit-taking institutions). Non-bank lenders are not included. "pp" means percentage points.
These findings describe what the data shows. They do not show that rate changes caused the share changes.

Files: `01_market_share.csv`, `02_rate_phases.csv`, `03_share_change_by_phase.csv`, `04_loan_to_deposit.csv`.

## Rate phases derived from the data (`02_rate_phases.csv`)

| Phase | Type | Months | Cash rate at end of phase |
|---|---|---|---|
| 1 | holding | Mar 2019 to May 2019 (3) | 1.50% |
| 2 | cutting | Jun 2019 to Aug 2020 (15) | 0.25% |
| 3 | holding | Sep 2020 to Oct 2020 (2) | 0.25% |
| 4 | cutting | Nov 2020 to Apr 2021 (6) | 0.10% |
| 5 | holding | May 2021 to Apr 2022 (12) | 0.10% |
| 6 | hiking | May 2022 to Apr 2024 (24) | 4.35% |
| 7 | holding | May 2024 to Jan 2025 (9) | 4.35% |
| 8 | cutting | Feb 2025 to Jan 2026 (12) | 3.60% |
| 9 | hiking | Feb 2026 to Oct 2026 (9) | 4.60% |

Phases 1 and 3 are only 2 to 3 months long, so share changes in them are small and should not be read as trends.

## Findings

1. **Macquarie Bank gained share in every phase, whatever the rate direction.** Its share of ADI housing loans
   rose from 2.11% (Mar 2019) to 7.66% (Oct 2026), and its share of household deposits from 1.05% to 6.81%.
   It gained share in all 9 phases and in all 4 products. The direction of the cash rate does not line up with
   who gains share in this period.

2. **Westpac lost share in 8 of 9 phases.** Its share of ADI housing loans fell from 23.88% to 20.16% (-3.72 pp).
   The largest loss is in investment housing loans: 28.45% to 20.87% (-7.58 pp).

3. **The four major banks lost share overall, most of all in investment lending.** Major banks' share fell from
   78.9% to 73.1% of housing loans, from 84.2% to 76.2% of investment housing loans, and from 75.6% to 72.2%
   of household deposits. Commonwealth Bank is the exception: its housing share rose slightly (25.10% to 25.63%),
   with investment lending up 3.2 pp.

4. **Some large moves are mergers, not customer switching.** Bank of Queensland's +1.37 pp in phase 5 matches
   ME Bank (1.28% share) leaving the data in January 2022. Heritage Bank (0.40%) and Greater Bank (0.24%)
   stopped reporting in February 2023; their shares moved to Heritage and People's Choice and to Newcastle
   Greater Mutual Group. Citigroup (0.41%) stopped reporting in May 2022 and Qudos Mutual (0.20%) in June 2025.
   These moves should be separated from organic gains when comparing banks.

5. **Persona: Bendigo and Adelaide Bank.** Its share of ADI housing loans rose from 2.37% (Mar 2019) to a peak
   of 2.86% (May 2022), then fell to 2.55% (Oct 2026). It lost share in the 2022 to 2024 hiking phase (-0.15 pp), the
   2025 cutting phase (-0.21 pp) and the 2026 hiking phase (-0.05 pp).
   - Investment housing: 2.47% (May 2022) to 1.82% (Oct 2026), the steepest fall of its three segments.
     Investment loans are 23% of its own housing book, against 33% for the ADI system.
   - Owner-occupied housing: 3.05% to 2.90% over the same period, a smaller fall. Rank 7 in Oct 2026.
   - Household deposits: 3.15% to 2.87%. Rank 7 in Oct 2026. Its household deposits equal 0.81 of its housing
     loans, the highest ratio among the eight largest housing lenders.
   - Loan-to-deposit ratio: 1.11 in Oct 2026 (1.17 in Mar 2019), the same level as Commonwealth Bank.

## Notes on the loan-to-deposit ratio (`04_loan_to_deposit.csv`)

Foreign bank branches (for example Agricultural Bank of China, HSBC's branch, Crédit Agricole) have very high
ratios, up to 38,017, because they take almost no resident deposits and are funded by their parent bank.
The ratio is only meaningful for banks that fund themselves with Australian deposits. For institutions with
more than AUD 20 billion in loans it ranges from 0.91 (Macquarie) to 5.78 (Bank of America branch) in Oct 2026.
420 bank-months have no resident deposits, so the ratio is left blank.
