# Arkansas COSL Scraper

This scraper extracts excess property data for all Arkansas counties from [cosl.org](https://www.cosl.org).

## Features

- **Scrapes A–Z owner name index**: Systematically crawls the entire alphabetized database.
- **Pagination**: Automatically iterates through all available pages per letter.
- **Deep Scraping**: Fetches specific details from each individual "View" page.
- **Data Extraction**:
  - Owner Name
  - Parcel Number
  - County
  - Amount
  - Legal Description
  - Owner Address
  - Deed & Deed Date
- **Incremental Storage**: Writes rows to `JSONL` format one-by-one to prevent data loss.
- **Reliability**: Built-in retry logic to handle network fluctuations or site timeouts.

## Architecture

The scraper follows the project's modular structure:

- **Script Location**: `sites/states/arkansas/cosl/`
- **Output Directory**: `data/arkansas/cosl/`

_Note: This scraper is generalized for COSL and extracts data across the entire state without specific county filtering._

---

## Usage

Ensure your virtual environment is activated, then run the scraper from the project root:

### Standard Execution:

```bash
python -m sites.states.arkansas.cosl.run
```
