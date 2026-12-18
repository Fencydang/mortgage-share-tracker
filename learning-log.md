# Learning log

> **Draft:** brief notes recorded by Claude Code during each milestone, for me to check and rewrite in my own words.
> Delete this note once the entries are rewritten.

---

## 2026-12-18 · M1 Setup

**What I did**
- Created the folder structure, `.gitignore` and `requirements.txt` (pinned versions).
- Created a virtual environment (`.venv`) and installed pandas, openpyxl, lxml, plotly, pytest.
- `git init`, connected the GitHub repo as `origin`, first commit and first push.
- Wrote `src/01_download.py`: finds the APRA back-series link on the page (the URL changes every month) and downloads it; converts the RBA cash rate table to CSV.

**Key concepts**
- Virtual environment: a separate Python and set of packages for one project.
- `.gitignore`: files Git does not track (`.venv`, `tracker.db`, cache files).
- Raw data is kept exactly as published; cleaning happens in a later script.
- Git basics: `status`, `add`, `commit`, `push`; `--amend` only before pushing.
- GitHub needs a Personal Access Token, not the account password, for `git push` over HTTPS.

**Problems and fixes**
- `SSL: CERTIFICATE_VERIFY_FAILED`: the python.org installer on macOS does not install root certificates. Fixed by running `Install Certificates.command`.
- RBA website returned `403 Forbidden` to scripts. Saved the page by hand from Safari (Page Source) and the script reads the saved file. Recorded in `data/raw/SOURCES.md`.
- First commit used an example email address. Fixed with `git commit --amend --reset-author` before pushing.

**What confused me / my own words**
- _(to write myself)_

---

## 2026-12-18 · M2 Database

**What I did**
- Wrote `sql/schema.sql`: a star schema with `dim_bank`, `dim_measure`, `dim_date`, `fact_balance`, `rate_decision`.
- Wrote `src/02_build_db.py`: cleans the raw files, unpivots APRA Table 1 (27 measure columns) into long form, loads SQLite.
- Wrote `tests/test_data.py`: 10 checks from CLAUDE.md section 9, all passing.

**Key concepts**
- Star schema: one fact table with numbers and keys; dimension tables with descriptions.
- Primary key, foreign key, `CHECK` and `NOT NULL` constraints make the database reject bad rows.
- Unpivot (`melt`): wide table to long table, same as "Unpivot Columns" in Power Query.
- A blank cell means "not reported", which is different from 0, so blanks are dropped, not filled with 0.
- ABN is the bank key, not the name: 9 ABNs changed name.
- Australian financial year is named by the year it ends (Oct 2026 is FY2027).

**Problems and fixes**
- CLAUDE.md said 37 institutions stop and 30 start. That was counted by name. Counted by ABN it is 28 and 21; the difference is the 9 renamed ABNs.
- RBA published the cash rate as a range in early 1990 (e.g. "17.00 to 17.50"). Stored as the midpoint.
- RBA column names contain a non-breaking space (`\xa0`).

**What confused me / my own words**
- _(to write myself)_

---

## 2026-12-18 · M3 Analysis

**What I did**
- Wrote four SQL files; each creates a view with the same name as the file.
- Wrote `src/03_run_analysis.py`: runs the SQL files in order and saves CSVs to `data/output/`.
- Checked the results and drafted `data/output/findings.md`.

**Key concepts**
- Window function: `SUM(...) OVER (PARTITION BY month_end, product)` gives the system total on every row.
- Rate phases derived from the data: last non-zero change decides cutting or hiking; 6 months with no change means holding.
- "Gaps and islands": `LAG` marks where a new phase starts; a running sum of those marks gives `phase_id`.
- `RANK()` to rank winners and losers within each phase.
- Measuring each phase from the end of the previous phase makes the phase changes add up to the full-period change.

**Problems and fixes**
- Loan-to-deposit ratio up to 38,017 for foreign bank branches, which take almost no Australian deposits. The ratio is only meaningful for deposit-funded banks.
- Some large share moves are mergers (ME Bank into Bank of Queensland, Heritage with People's Choice, Citigroup exit), not customers switching.

**What confused me / my own words**
- _(to write myself)_

---

## 2026-12-18 · M4 Dashboard

**What I did**
- Wrote `src/04_build_dashboard.py`: builds `docs/index.html` with Plotly from the CSVs in `data/output/`.
- Three views: Overview, Bank profile (menu to pick a bank), Rate phases (menu to pick a phase), then three recommendations for Bendigo and a footer with sources and APRA attribution.
- Checked the page in a browser at desktop size, including both menus.

**Key concepts**
- Every number in the page text is computed in the script, so the text stays correct when the data is refreshed.
- Chart design rules: no dual y-axis (cash rate and share are separate charts); highlight the few banks in the story and grey the rest; label lines at their end; text in ink colour, not the line colour.
- Gains in blue, losses in red; rate phases shaded in grey with names, so they do not compete with gain/loss colours.
- Plotly dropdown menus (`updatemenus`) switch which traces are visible, so the page needs no server.

**Problems and fixes**
- Charts were blank because plotly.js loaded from a CDN was blocked. Saved `docs/plotly.min.js` next to the page so it works offline too.
- The preview showed a static snapshot, so served `docs/` with `python3 -m http.server`, the same way GitHub Pages serves it.
- Fixed layout issues found by looking at the page: time axes not aligned, value labels covering bank names, a clipped end label.
- The menu view showed Greater Bank −0.27 pp and Newcastle Greater Mutual +0.28 pp: another merger, missed because the threshold was 0.3%. Lowered it to 0.2%.
- Bendigo's peak is May 2022 (2.86%), not April; updated `findings.md` to match.

**What confused me / my own words**
- _(to write myself)_

---

## 2026-12-18 · M5 Publish

**What I did**
- Wrote `docs/methodology.md`: scope, sources, data model, definitions, rate phase rule, data issues, revisions, checks, limits.
- Wrote `README.md`: business problem, key findings, recommendations, data, data model, how to run, limits, how this was built.
- Turned on GitHub Pages (branch `main`, folder `/docs`). Live dashboard: https://fencydang.github.io/mortgage-share-tracker/

**Key concepts**
- GitHub Pages serves static files from the repo for free (public repos), so a Plotly HTML page works as a live demo with no server.
- A README for recruiters leads with the business question and decision, then findings, then tools.
- A methodology page makes every number checkable: definitions, data issues, how they were handled, what the analysis cannot say.
- Honest attribution: data licence (APRA, CC BY 3.0 AU, no endorsement) and how the project was built (with Claude Code).

**Problems and fixes**
- Pages only works on public repos on a free account; checked the repo was public before turning it on.

**What confused me / my own words**
- _(to write myself)_
