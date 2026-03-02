Walworth County Sale Results Scraper

A Python-based web scraper that extracts tax sale results from archived PDF files published by Walworth County, Wisconsin, parses structured table data, and exports the results into CSV and JSON (schema-compliant) formats.

📌 Overview

This scraper:

Crawls the Walworth County Archive page

Identifies all “Sale Results (PDF)” links

Downloads each PDF

Extracts tabular property sale data using pdfplumber

Cleans and normalizes price fields

Exports:

walworth_county_sale_results.csv

walworth_results.json

🗂 Data Extracted Per Property

Each record contains:

Field	Description
title	Tax Key Number
price	Cleaned prevailing bid amount (float)
description	Municipality, Ward, Legal Description, Buyer/Status
🛠 Requirements

Install dependencies:

pip install requests beautifulsoup4 pdfplumber pandas

Python Version

Recommended: Python 3.9+

📁 Project Structure (Recommended)
walworth_scraper/
│
├── main.py
├── README.md
├── walworth_county_sale_results.csv   # generated
└── walworth_results.json              # generated

⚙️ Configuration

The script uses the following constants:

BASE_URL = "https://www.co.walworth.wi.us/Archive.aspx?AMID=38"
ROOT_URL = "https://www.co.walworth.wi.us/"
COUNTY = "Walworth"
STATE = "Wisconsin"


You may update these values if scraping a different archive source.

🚀 How to Run

From the project directory:

python main.py


If your file name is different:

python your_filename.py

🔍 Technical Breakdown
1️⃣ Archive Scraping

Uses requests with headers to avoid blocking.

Parses HTML via BeautifulSoup.

Filters anchor tags containing "Sale Results" and "PDF".

2️⃣ PDF Parsing Strategy

The scraper uses pdfplumber with:

vertical_strategy = "lines"
horizontal_strategy = "lines"


This ensures:

Proper grid alignment

Correct column mapping

Minimal column shifting errors

3️⃣ Column Mapping Logic

From extracted tables:

Column Index	Mapped To
0	Municipality
1	Tax Key #
2	Ward
3	Legal Description
4	Prevailing Bid
5	Buyer / Status

Merged cells are handled by tracking the previous Municipality value.

4️⃣ Currency Cleaning

The function clean_currency():

Removes $, commas, whitespace

Handles values like:

N/A

NO BID

RELIST

NONE

Returns float

Defaults to 0.0 if invalid

📤 Output Files
1️⃣ CSV Output
walworth_county_sale_results.csv


Flat structure:

title,price,description

2️⃣ JSON Output
walworth_results.json


Schema:

{
  "county": "Walworth",
  "state": "Wisconsin",
  "items": [
    {
      "title": "XX-XXXX-XXX",
      "price": 12345.00,
      "description": "Muni: ... | Ward: ... | Legal: ... | Buyer/Status: ..."
    }
  ]
}

⚠️ Error Handling

The scraper gracefully handles:

HTTP failures

PDF corruption

Empty tables

Invalid currency fields

Missing merged-cell values

If no records are found:

Scraper completed but no records were found. Check PDF access.

🔎 Common Issues & Fixes
❌ PDFs Not Downloading

Verify network access

Ensure the archive page is accessible

Increase request timeout if needed

❌ Zero Records Extracted

The PDF layout may have changed

Adjust extract_tables() strategies

Inspect PDF manually with:

page.extract_text()

📈 Performance Notes

Runs synchronously (sequential PDF downloads).

Suitable for archive datasets under ~100 PDFs.

For scaling:

Implement concurrency with concurrent.futures

Add retry logic with backoff

Cache processed URLs

🧠 Future Improvements

Add proxy support

Add logging system instead of print()

Deduplicate tax keys

Save raw PDF text for audit

Add CLI arguments for dynamic county selection

📄 License

For educational and data-collection use. Ensure compliance with the county's terms of service before production deployment.

✔ Example Success Output
========================================
SUCCESS: Data perfectly aligned with table layout.
Total Properties: 142
Output: walworth_county_sale_results.csv
========================================