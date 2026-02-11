# Baxter County Scraper

This scraper extracts excess property data for Baxter County (BAXT) from cosl.org.

## Features

- Scrapes A-Z
- Filters only BAXT county
- Fetches details from each "View" page
- Writes rows to JSONL incrementally

## Usage

```bash
python -m cli.main run arkansas/baxter
python -m sites.states.arkansas.baxter.run
```
