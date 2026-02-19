# Mohave County Excess Proceeds Scraper

## Overview
Scrapes excess proceeds data from Mohave County Treasurer's website (static website).

**Website**: https://www.mohave.gov/departments/treasurer/general-use/excess-proceeds-list/

## Data Fields
- **Case Number**: Trustee sale case number
- **Trustor**: Name of the property trustor
- **Deposit Date**: Date the excess funds were deposited
- **Deposit Amount**: Original deposit amount
- **Current Balance**: Current available balance

## Running
```bash
# Direct module execution
python -m site.states.arizona.mohave.run

# Via CLI
python -m cli.main run arizona/mohave
```

## Configuration
Edit `config.yaml` for site-specific settings (URL, timeouts, etc.).

## Structure
- **scraper.py**: Loops through static table rows and extracts data
- **selectors.py**: CSS selectors for table columns
- **parser.py**: Normalizes and validates scraped data
- **serializer.py**: Formats data for backend API
- **schema.json**: JSON schema for data validation

## Notes
- This is a static table scraper (no pagination or dynamic content)
- Automatically loops through all rows until end of table
- Handles currency parsing (removes $ and commas)
