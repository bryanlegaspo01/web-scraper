# Benton County, AR - Tax Overage Scraper

## Overview
This module automates the identification of unclaimed tax surplus funds for **Benton County, Arkansas**. 

Unlike county-level scrapers, this tool targets the **Commissioner of State Lands (COSL)**, which centralizes excess proceeds for the entire state. The scraper automatically downloads the official state database, parses the Excel file, and filters specifically for Benton County records that meet your high-value criteria.

## Features
* **Automated Retrieval:** Navigates the COSL portal and handles the download of the `excessproceeds.xlsx` master file.
* **Smart Parsing:** Uses `pandas` to read the Excel file directly, eliminating the need to scrape thousands of HTML rows.
* **Filtering:** * **County:** Strictly filters for "BENTON".
    * **Value:** Only keeps records above your configured threshold (Default: $2,000).
* **Output:** Generates clean CSV and JSON files in `data/processed/` ready for skip tracing.

## Prerequisites
Ensure you have the required Python libraries installed:

```bash
pip install selenium pandas openpyxl pyyaml