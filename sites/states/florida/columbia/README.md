# Columbia County Scraper

![Python](https://img.shields.io/badge/python-3.10+-blue) ![Status](https://img.shields.io/badge/status-active-brightgreen)

A **Python scraper** to collect unclaimed tax deed funds from **Columbia County, FL**.  
It extracts property records—including certificate numbers, parcel IDs, owner info, and unclaimed amounts—and saves them into **CSV** and **JSON** for auditing, analysis, or record-keeping.

---

## Features

-  Scrapes unclaimed tax deed funds from Columbia County, FL  
-  Extracts:
  - Certificate Number  
  - Parcel ID  
  - Case Number  
  - Unclaimed Amount  
  - One Year Mark  
  - Owner Name / Address  
-  Saves results as **CSV** and **JSON**  
-  Logs each run for auditing  
-  Modular and reusable structure  

---

## Project Structure

columbia/
├── config.yaml # URLs, headers, output paths
├── parser.py # HTML table parsing logic
├── scraper.py # Scraping workflow
├── selectors.py # HTML selectors
├── schema.json # Output data schema
├── serializer.py # CSV/JSON helpers
└── run.py # Entry point


---

## Requirements

- Python 3.10+  
- Install dependencies:

```bash
pip install -r requirements.txt
```

- Dependencies:
    - requests
    - beautifulsoup4
    - lxml
    - pandas

## Usage
- Run the scraper:
```bash
python -m sites.states.florida.columbia.run
```
- What happens:

1. Fetches the unclaimed tax deed HTML page.
2. Parses parcel and owner records from the table.
3. Saves records as CSV and JSON.
4. Logs each run for auditing.

## Output
- Saved to:
```bash
data/raw/columbia_fl_unclaimed_tax_deed_funds.csv
data/raw/columbia_fl_unclaimed_tax_deed_funds.json
```

Each record contains:
| Field                | Description                               |
| -------------------- | ----------------------------------------- |
| Certificate Number   | Unique certificate number                 |
| Parcel ID            | Property parcel identifier                |
| Case Number          | Case number                               |
| Unclaimed Amount     | Amount of unclaimed funds                 |
| One Year Mark        | Date marking one year of unclaimed status |
| Owner Name / Address | Name and address of owner                 |
| County               | "Columbia"                                |
| State                | "FL"                                      |
| Source URL           | URL of the scraped page                   |
| Scraped timestamp    | ISO 8601 timestamp                        |


---

## Fault Tolerance

- Skips empty or malformed table rows automatically
- Skips empty or malformed table rows automatically
- Logs each step for audit purposes
- Saves all results at the end of each run; progress is preserved only if the script completes normally