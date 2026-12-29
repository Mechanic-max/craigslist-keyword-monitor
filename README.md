# Craigslist Keyword Monitor

A suite of three Python scrapers for monitoring Craigslist classified listings across Canadian and US cities by category and keyword, with deduplication and export to either local CSV files or Google Sheets.

> **Archive Notice:** This repository is an archived portfolio project. Craigslist's dynamic search DOM, CSS selectors, and anti-scraping controls may have changed since these scripts were originally written.

## Features & Workflow

All three scripts read target `category,keyword` pairs from `input.csv` (no header row; see `input.example.csv`), discover city URLs from `https://www.craigslist.org/about/sites` for Canada and the US, and deduplicate listings before saving:

1. **`craigslist_csv_scraper.py` (Selenium + CSV + Pagination)**
   - Uses `requests` + `scrapy.selector.Selector` to discover cities and category URLs, then drives Chrome via Selenium to paginate through search results (`cl-next-page`), match keywords, and append unique listings to `Data.csv`.
2. **`craigslist_gsheets_scraper.py` (Selenium + Google Sheets)**
   - Uses Selenium to load dynamic Craigslist category pages, filters postings by keyword (with timestamps), checks existing records in a Google Sheet via `gspread`, and appends only new postings.
3. **`craigslist_requests_scraper.py` (Pure HTTP Requests + CSV)**
   - Lightweight, browser-free variant using `requests` and `scrapy.selector.Selector` for static search results, deduplicating and exporting matches to `Data.csv`.

## Project Structure

```text
craigslist-keyword-monitor/
├── craigslist_csv_scraper.py        # Selenium paginated scraper -> Data.csv
├── craigslist_gsheets_scraper.py    # Selenium scraper -> Google Sheets
├── craigslist_requests_scraper.py   # Lightweight requests scraper -> Data.csv
├── input.example.csv                # Sample category,keyword input file
├── .env.example                     # Google Sheets environment variable template
├── requirements.txt
├── .gitignore
└── README.md
```

## Tech Stack

- **Python 3**
- **HTTP & Parsing:** `requests`, `scrapy` (`Selector`)
- **Browser Automation:** `selenium`
- **Google Sheets & Config:** `gspread`, `oauth2client`, `python-dotenv`

## Setup & Usage

1. Create a virtual environment and install dependencies:

   ```bash
   python -m venv .venv
   # Windows: .venv\Scripts\activate
   # macOS/Linux: source .venv/bin/activate

   pip install -r requirements.txt
   ```

2. Create your `input.csv` from the example template (`category,keyword` per line, no header row):

   ```bash
   cp input.example.csv input.csv
   ```

3. Run one of the CSV scrapers:

   ```bash
   python craigslist_csv_scraper.py
   # or lightweight requests-only version:
   python craigslist_requests_scraper.py
   ```

4. For the Google Sheets version, copy `.env.example` to `.env`, place your Google Service Account JSON key at the path configured in `GOOGLE_CREDENTIALS_FILE`, share your target Google Sheet with the service account email, and run:

   ```bash
   cp .env.example .env
   python craigslist_gsheets_scraper.py
   ```

## Disclaimer

This repository is provided for educational and portfolio demonstration purposes only. Always respect Craigslist's Terms of Use and rate limits before running any automated scraping.
