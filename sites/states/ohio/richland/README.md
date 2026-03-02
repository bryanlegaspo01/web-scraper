# Richland County Surplus Scraper

A modular web scraping tool built with Playwright for extracting surplus property sales data from county government websites.

## Features

- Automated data extraction using Playwright
- Support for Cloudflare-protected sites via CDP (Chrome DevTools Protocol)
- Multi-page navigation and pagination handling
- Exports to JSON and CSV formats
- Modular architecture organized by state/county
- Configurable scraping parameters per site

## Installation

```bash
pip install -r requirements.txt
playwright install chromium
```

## Project Structure

```
sites/states/{state}/{county}/
├── config.yaml       # Configuration
├── scraper.py        # Playwright scraping logic
├── parser.py         # HTML parsing
├── serializer.py     # Data formatting
├── selectors.py      # CSS selectors
├── run.py            # Entry point
└── schema.json       # Data schema
```

## Output

Data is saved in two formats:

- **JSON**: `data/{state}/{county}/{county}_{timestamp}.json`
- **CSV**: `data/{state}/{county}/{county}_{timestamp}.csv`

Logs: `logs/{state}/{county}/{date}.log`

## Notes

- CDP mode recommended for Cloudflare-protected sites
- Requires Edge browser for CDP on Windows
- Browser profile persists sessions to bypass bot detection
