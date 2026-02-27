# Marion County Scraper
This module scrapes Marion County, Florida tax deed surplus data by combining PDF parsing and live parcel lookups from the Marion County Property Appraiser website. It supports incremental progress saving, allowing the scraper to resume safely after interruptions.


# Features

Downloads and parses the official Marion County surplus PDF
Extracts parcel numbers using structured PDF text parsing
Scrapes property owner information via Selenium
Resumes scraping from the last saved progress
Saves enriched results to CSV format
Headless browser support with configurable timeouts

# Project Structure

marion/
├── config/            # Site configuration and metadata
├── parser.py          # PDF text parsing logic
├── scraper.py         # Main scraping workflow
├── selectors.py       # HTML selectors for parcel lookup
├── schema.json        # Output data schema
├── serializer.py      # CSV serialization helpers
└── run.py             # Entry point script

# Requirements
Python 3.10+
Google Chrome (for Selenium)

Python Dependencies

Installed via requirements.txt:

pip install -r requirements.txt

selenium
webdriver-manager
pdfplumber
pandas
requests
beautifulsoup4
lxml

# Usage

Run the scraper using the site runner or scheduler:

python run.py


The scraper will:

Download the surplus PDF (if not already present)
Extract parcel records
Look up owner information per parcel
Save progress incrementally to CSV

# Output

Enriched data is saved to:
data/enriched/marion_property_search.csv

Each record includes:
Parcel Number
County
State
Source PDF
Scraped timestamp
Owner Name

# Fault Tolerance

Automatically skips already-processed parcels
Saves progress every N records
Final save is guaranteed even if the process exits unexpectedly