# Sumter County, Florida - Scraper

## Overview
Scrapes surplus claims and property sale data from Sumter County, Florida.  
Converts PDFs and website data into structured CSV and JSON datasets, including parcel details, owner info, sale amounts, amount owed, and surplus amounts.

## Stack
- Python
- Requests
- pdfplumber
- PyYAML

## Workflow
1. Fetch the latest PDF from Sumter County or Google Sheets export endpoint  
2. Parse PDF to extract parcel numbers, owner names, and surplus amounts  
3. Load existing progress to avoid reprocessing parcels  
4. Enrich data using Playwright to fetch sale prices and calculate amount owed  
5. Merge old and new records  
6. Export final dataset to CSV and JSON  

## Run
```bash
pip install requests pdfplumber pyyaml playwright beautifulsoup4
python -m sites.states.florida.sumter.run
```

## Output

JSON: Tracks progress and stores all parcel data

CSV: Structured dataset for analysis including:
    - Parcel number
    - Owner name
    - Sale date
    - Sale price
    - Amount owed
    - Amount of surplus
    - Status:
        - `done`: Successfully scraped and enriched
        - `no_data`: No data available for the parcel
        - `no_parcel`: Parcel number not found
        - `failed`: Processing failed due to an error    