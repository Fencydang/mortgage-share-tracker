# Raw data sources

Prepared on 2026-12-18 by `src/01_download.py`. Data is kept as published, with no cleaning.

| File | Source | URL | How it was obtained |
|---|---|---|---|
| `apra_madis_back_series.xlsx` | APRA, Monthly Authorised Deposit-taking Institution Statistics, back-series | https://www.apra.gov.au/system/files/2026-11/Monthly%20authorised%20deposit-taking%20institution%20statistics%20back-series%20March%202019%20-%20October%202026_0.xlsx | Downloaded by the script |
| `rba_cash_rate_page.html` | Reserve Bank of Australia, cash rate target page | https://www.rba.gov.au/statistics/cash-rate/ | Saved by hand from a web browser, because the RBA website blocks scripted requests |
| `rba_cash_rate.csv` | The cash rate table from the page above | https://www.rba.gov.au/statistics/cash-rate/ | Converted from the saved page by the script, values unchanged |

APRA data: source Australian Prudential Regulation Authority (APRA), licensed under
Creative Commons Attribution 3.0 Australia. APRA does not endorse this project.

APRA revises past figures, so a later edition of the back-series can give
slightly different numbers for the same month.
