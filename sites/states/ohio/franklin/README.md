# Franklin County Scraper

## Overview

Scrapes surplus items from Franklin County website.

## Running

```bash
# Direct
python -m sites.states.ohio.franklin.run

# Via CLI
python -m cli.main run ohio/franklin
```

## Configuration
Edit `config.yaml` for site-specific settings.

## Selectors
Update `selectors.py` if site structure changes.

```text
franklin/
├── config.yaml       # Site-specific configuration
├── scraper.py        # Selenium navigation logic
├── parser.py         # BeautifulSoup HTML parsing
├── selectors.py      # CSS/XPath selectors
├── serializer.py     # Backend format serialization
├── schema.json       # Data schema definition
├── run.py           # Standalone runner
└── README.md        # This file
```