# Project Structure

## Overview
Modular web scraping infrastructure organized by state → county hierarchy.

## Directory Layout

```
scraping-server/
├── config/                        # Global configuration
│   ├── environment.yaml           # dev/staging/prod settings
│   ├── logging.yaml               # logging configuration
│   └── backend.yaml               # backend API settings
│
├── core/                          # Shared framework
│   ├── base/                      # Base classes
│   │   ├── scraper.py            # BaseScraper
│   │   └── parser.py             # BaseParser
│   │
│   ├── backend/                   # Backend integration
│   │   └── client.py             # API client
│   │
│   ├── proxy/                     # Proxy management (if needed)
│   │
│   ├── browser.py                 # WebDriver factory
│   ├── logger.py                  # Logging utilities
│   └── exceptions.py              # Custom exceptions
│
├── site/                          # All site scrapers
│   ├── states/                    # State/county surplus sites
│   └── enrichment/                # OSINT/enrichment sites
│   ├── {state}/                  # e.g., california, florida, ohio, arkansas
│   │   ├── config.yaml           # State-level defaults
│   │   │
│   │   └── {county}/             # e.g., los_angeles, harris
│   │       ├── config.yaml       # County-specific config
│   │       ├── scraper.py        # Scraper implementation
│   │       ├── selectors.py      # CSS/XPath selectors
│   │       ├── parser.py         # HTML parser
│   │       ├── serializer.py     # Backend serializer
│   │       ├── schema.json       # Data schema
│   │       ├── run.py           # Standalone runner
│   │       └── README.md         # Documentation
│
├── cli/                           # Command-line interface
│   └── main.py                   # python -m cli.main run {state}/{county}
│
├── scheduler/                     # Job scheduling
│   ├── jobs.yaml                 # Job definitions
│   └── scripts/                  # Cron scripts
│
├── data/                          # Output data (mirrors state/county structure)
│   ├── {state}/{county}/
│   ├── failed/
│   └── _archive/
│
├── logs/                          # Logs (mirrors state/county structure)
│   └── {state}/{county}/
│
└── tests/                         # Tests (mirrors state/county structure)
    ├── unit/                      # Core unit tests
    ├── integration/               # Integration tests
    └── site/states/{state}/       # County-specific tests
```

## Key Features

### 1. Independent Execution
Each county scraper is fully self-contained and can run independently:
```bash
python -m states.california.los_angeles.run
python -m cli.main run california/los_angeles
```

### 2. Configuration Hierarchy
- Global config in `config/`
- State defaults in `site/states/{state}/config.yaml`
- County specifics in `site/states/{state}/{county}/config.yaml`

### 3. Modular Components
Each county contains:
- **scraper.py**: Navigation and data extraction
- **selectors.py**: CSS/XPath selectors
- **parser.py**: HTML → normalized dict
- **serializer.py**: Normalized → backend format
- **schema.json**: Data contract
- **run.py**: Standalone entry point

### 4. Organized Output
Data and logs mirror the state/county structure for easy tracking.

## Adding a New Site

1. Create directory: `site/states/{state}/{county}/`
2. Copy template from existing county
3. Update:
   - config.yaml (URL, timeouts)
   - selectors.py (site-specific selectors)
   - scraper.py (navigation logic)
   - parser.py (data extraction)
   - serializer.py (backend format)
   - schema.json (data contract)
4. Test: `python -m states.{state}.{county}.run`

## Running Sites

```bash
# Single county
python -m cli.main run california/los_angeles

# Via cron
./scheduler/scripts/run_all.sh

# Direct execution
python -m site.states.ohio.example_county.run
```
