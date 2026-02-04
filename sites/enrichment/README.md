# Enrichment Sites

This directory contains scrapers for external websites used for OSINT (Open Source Intelligence), enrichment, and extracting additional information.

## Purpose

These scrapers complement the county surplus auction data by:
- Validating property information
- Enriching data with additional details
- Cross-referencing public records
- Gathering contextual information

## Structure

Each enrichment site should have its own directory:

```
enrichment/
├── site_name/
│   ├── __init__.py
│   ├── config.yaml
│   ├── scraper.py
│   ├── parser.py
│   ├── schema.json
│   └── README.md
```

## Adding a New Enrichment Site

1. Create a new directory for the site
2. Implement the scraper following the base scraper pattern
3. Define the data schema
4. Document the site's purpose and usage
