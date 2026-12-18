"""
Get the two raw data sources into data/raw/.

1. APRA Monthly Authorised Deposit-taking Institution Statistics (MADIS),
   back-series XLSX, downloaded automatically. The file URL changes every
   month, so we read the APRA page and pick the .xlsx link whose file name
   contains "back-series".
2. RBA cash rate target table. The RBA website blocks scripted requests
   (HTTP 403), so this step is manual: save the page from a web browser as
   data/raw/rba_cash_rate_page.html, then this script converts its table to CSV.

The data is kept as published, with no cleaning. Cleaning happens in
src/02_build_db.py, so the raw data always matches the source.

Run from the project root:
    python src/01_download.py
"""

import re
from datetime import date
from io import StringIO
from pathlib import Path
from urllib.parse import unquote, urljoin
from urllib.request import Request, urlopen

import pandas as pd

APRA_PAGE = "https://www.apra.gov.au/monthly-authorised-deposit-taking-institution-statistics"
RBA_PAGE = "https://www.rba.gov.au/statistics/cash-rate/"

# Paths are built from this file's location, so the script works
# no matter which folder it is run from.
PROJECT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_DIR / "data" / "raw"
APRA_FILE = RAW_DIR / "apra_madis_back_series.xlsx"
RBA_PAGE_FILE = RAW_DIR / "rba_cash_rate_page.html"  # saved by hand from a browser
RBA_FILE = RAW_DIR / "rba_cash_rate.csv"
SOURCES_FILE = RAW_DIR / "SOURCES.md"

# Some websites refuse requests that do not say what client is asking.
HEADERS = {"User-Agent": "Mozilla/5.0 (mortgage-share-tracker student project)"}


def fetch(url):
    """Download a URL and return its content as bytes."""
    request = Request(url, headers=HEADERS)
    with urlopen(request, timeout=120) as response:
        return response.read()


def find_back_series_link(page_html):
    """Return the full URL of the first .xlsx link whose name contains 'back-series'."""
    links = re.findall(r'href="([^"]+\.xlsx)"', page_html)
    for link in links:
        # Links are URL-encoded (spaces become %20), so decode before checking.
        if "back-series" in unquote(link).lower():
            return urljoin(APRA_PAGE, link)
    raise RuntimeError(
        "No back-series XLSX link found on the APRA page. "
        "The page layout may have changed: check the page by hand."
    )


def download_apra():
    """Find and save the MADIS back-series XLSX. Return its source URL."""
    page_html = fetch(APRA_PAGE).decode("utf-8")
    file_url = find_back_series_link(page_html)
    print(f"APRA file found: {unquote(file_url)}")
    APRA_FILE.write_bytes(fetch(file_url))
    print(f"Saved {APRA_FILE.name} ({APRA_FILE.stat().st_size / 1e6:.1f} MB)")
    return file_url


def convert_rba():
    """Read the cash rate table from the saved RBA page and save it as CSV.

    Return False if the saved page is missing, so main() can stop early.
    """
    if not RBA_PAGE_FILE.exists():
        print(
            "\nRBA page not found. The RBA website blocks scripts, so save it by hand:\n"
            f"  1. Open {RBA_PAGE} in a web browser.\n"
            "  2. Safari: File > Save As..., Format: Page Source.\n"
            "     Chrome: File > Save Page As..., Format: Webpage, HTML Only.\n"
            f"  3. Save it as {RBA_PAGE_FILE.relative_to(PROJECT_DIR)}\n"
            "  4. Run this script again."
        )
        return False
    page_html = RBA_PAGE_FILE.read_text(encoding="utf-8")
    # read_html returns every <table> on the page; keep the cash rate one.
    tables = pd.read_html(StringIO(page_html), match="Cash rate target")
    cash_rate = tables[0]
    cash_rate.to_csv(RBA_FILE, index=False)
    print(f"Saved {RBA_FILE.name} ({len(cash_rate)} rows, columns: {list(cash_rate.columns)})")
    return True


def write_sources(apra_url):
    """Record where each raw file came from and when, for anyone checking the data."""
    today = date.today().isoformat()
    text = f"""# Raw data sources

Prepared on {today} by `src/01_download.py`. Data is kept as published, with no cleaning.

| File | Source | URL | How it was obtained |
|---|---|---|---|
| `{APRA_FILE.name}` | APRA, Monthly Authorised Deposit-taking Institution Statistics, back-series | {apra_url} | Downloaded by the script |
| `{RBA_PAGE_FILE.name}` | Reserve Bank of Australia, cash rate target page | {RBA_PAGE} | Saved by hand from a web browser, because the RBA website blocks scripted requests |
| `{RBA_FILE.name}` | The cash rate table from the page above | {RBA_PAGE} | Converted from the saved page by the script, values unchanged |

APRA data: source Australian Prudential Regulation Authority (APRA), licensed under
Creative Commons Attribution 3.0 Australia. APRA does not endorse this project.

APRA revises past figures, so a later edition of the back-series can give
slightly different numbers for the same month.
"""
    SOURCES_FILE.write_text(text)
    print(f"Saved {SOURCES_FILE.name}")


def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    apra_url = download_apra()
    if convert_rba():
        write_sources(apra_url)


if __name__ == "__main__":
    main()
