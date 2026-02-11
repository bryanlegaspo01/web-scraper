# Architecture Overview

## Design Principles

1. **Modularity**: Each state/county is an independent module
2. **Reusability**: Shared framework in `core/`
3. **Scalability**: Easy to add new states/counties and enrichment sites
4. **Independence**: Each scraper runs standalone
5. **Maintainability**: Clear separation of concerns

## Complete Structure

```
scraping-server/
│
├── 📋 Configuration Files
│   ├── .env.example              # Environment secrets template
│   ├── .gitignore                # Git ignore rules
│   ├── requirements.txt          # Python dependencies
│   ├── README.md                 # Project overview
│   ├── STRUCTURE.md              # Directory structure
│   ├── QUICKSTART.md             # Getting started guide
│   └── ARCHITECTURE.md           # This file
│
├── 🔧 Global Configuration (config/)
│   ├── environment.yaml          # Environment settings (dev/staging/prod)
│   ├── logging.yaml              # Logging configuration
│   └── backend.yaml              # Backend API configuration
│
├── 🏗️ Core Framework (core/)
│   │
│   ├── base/                     # Abstract base classes
│   │   ├── scraper.py           # BaseScraper - all scrapers extend this
│   │   └── parser.py            # BaseParser - all parsers extend this
│   │
│   ├── backend/                  # Backend integration
│   │   └── client.py            # API client for sending data
│   │
│   ├── proxy/                    # Proxy management (optional)
│   │   ├── provider.py          # Proxy source interfaces
│   │   ├── rotator.py           # Rotation strategies
│   │   └── validators.py        # Health checks
│   │
│   ├── browser.py                # WebDriver factory
│   ├── logger.py                 # Logging utilities
│   ├── exceptions.py             # Custom exceptions
│   └── utils.py                  # Shared utilities
│
├── 🗺️ Site Scrapers (sites/)
│   │
│   ├── states/                   # State/county surplus sites
│   │   │
│   │   ├── california/
│   │   │   ├── config.yaml      # State-level defaults
│   │   │   │
│   │   │   ├── los_angeles/
│   │   │   │   ├── config.yaml  # Site URL, timeouts, etc.
│   │   │   │   ├── scraper.py   # Selenium navigation logic
│   │   │   │   ├── selectors.py # CSS/XPath selectors
│   │   │   │   ├── parser.py    # HTML → normalized dict
│   │   │   │   ├── serializer.py # Normalized → backend format
│   │   │   │   ├── schema.json  # Backend data contract
│   │   │   │   ├── run.py       # Standalone runner
│   │   │   │   └── README.md    # County-specific docs
│   │   │   │
│   │   │   └── san_francisco/   # Same structure as above
│   │   │
│   │   ├── florida/
│   │   │   ├── config.yaml
│   │   │   └── miami_dade/      # Same structure
│   │   │
│   │   ├── ohio/
│   │   │   ├── config.yaml
│   │   │   └── example_county/  # Same structure
│   │   │
│   │   └── arkansas/
│   │       ├── config.yaml
│   │       └── example_county/  # Same structure
│   │
│   └── enrichment/               # OSINT/enrichment sites
│       ├── README.md            # Enrichment sites overview
│       └── {site_name}/         # External data sources
│           ├── config.yaml
│           ├── scraper.py
│           ├── parser.py
│           └── schema.json
│
├── 💻 Command Line Interface (cli/)
│   └── main.py                   # CLI entry point
│                                 # Usage: python -m cli.main run {state}/{county}
│
├── ⏰ Scheduler (scheduler/)
│   ├── jobs.yaml                 # Job definitions
│   └── scripts/
│       └── run_all.sh           # Run all enabled sites
│
├── 💾 Data Storage (data/)
│   ├── california/
│   │   ├── los_angeles/         # Output: YYYY-MM-DD.json
│   │   └── san_francisco/
│   ├── florida/
│   │   └── miami_dade/
│   ├── ohio/
│   │   └── example_county/
│   ├── arkansas/
│   │   └── example_county/
│   ├── failed/                  # Failed scrapes/sends
│   │   ├── california/
│   │   ├── florida/
│   │   ├── ohio/
│   │   └── arkansas/
│   └── _archive/                # Historical data
│
├── 📝 Logs (logs/)
│   ├── california/
│   │   ├── los_angeles/         # YYYY-MM-DD.log
│   │   └── san_francisco/
│   ├── florida/
│   │   └── miami_dade/
│   ├── ohio/
│   │   └── example_county/
│   ├── arkansas/
│   │   └── example_county/
│   └── system.log               # Global system log
│
└── 🧪 Tests (tests/)
    ├── conftest.py              # Pytest configuration
    │
    ├── unit/                    # Core framework tests
    │   ├── test_browser.py
    │   ├── test_proxy.py
    │   └── test_backend_client.py
    │
    ├── integration/             # Cross-component tests
    │   ├── test_serializers.py
    │   └── test_end_to_end.py
    │
    └── sites/states/             # County-specific tests
        ├── california/
        │   ├── test_los_angeles.py
        │   └── test_san_francisco.py
        ├── florida/
        │   └── test_miami_dade.py
        ├── ohio/
        │   └── test_example_county.py
        └── arkansas/
            └── test_example_county.py
```

## Component Responsibilities

### Core Framework (`core/`)
- **browser.py**: Creates and configures Selenium WebDriver
- **logger.py**: Centralized logging setup
- **exceptions.py**: Custom exception hierarchy
- **base/scraper.py**: Abstract scraper class with common methods
- **base/parser.py**: Abstract parser interface
- **backend/client.py**: HTTP client for backend API

### County Modules (`sites/states/{state}/{county}/`)
Each county is completely self-contained:

1. **config.yaml**: Site-specific configuration
   - URL, timeouts, retry settings
   - Inherits from state and global config

2. **scraper.py**: Selenium automation
   - Extends `BaseScraper`
   - Handles navigation, pagination, interaction
   - Returns raw HTML or data

3. **selectors.py**: Element locators
   - All CSS/XPath selectors in one place
   - Easy to update when site changes

4. **parser.py**: Data extraction
   - Extends `BaseParser`
   - Converts raw HTML to normalized dict
   - Handles various HTML structures

5. **serializer.py**: Backend formatting
   - Transforms normalized data to backend schema
   - Validates against schema.json

6. **schema.json**: Data contract
   - JSON Schema for backend API
   - Ensures data consistency

7. **run.py**: Standalone execution
   - Can run without CLI
   - Useful for debugging

8. **README.md**: Documentation
   - Site-specific notes
   - Known issues, quirks

## Data Flow

```
┌─────────────────────────────────────────────────┐
│  1. Configuration Loading                       │
│  Global → State → County                        │
└────────────────┬────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────┐
│  2. Browser Setup                               │
│  core/browser.py creates WebDriver              │
└────────────────┬────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────┐
│  3. Scraping (scraper.py)                       │
│  Navigate site, interact, extract raw data      │
└────────────────┬────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────┐
│  4. Parsing (parser.py)                         │
│  Raw HTML → Normalized dict                     │
└────────────────┬────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────┐
│  5. Serialization (serializer.py)               │
│  Normalized dict → Backend schema                │
└────────────────┬────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────┐
│  6. Backend Submission                          │
│  core/backend/client.py sends to API            │
└────────────────┬────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────┐
│  7. Persistence                                 │
│  Save to data/{state}/{county}/DATE.json        │
│  Log to logs/{state}/{county}/DATE.log          │
└─────────────────────────────────────────────────┘
```

## Configuration Hierarchy

Configuration is loaded and merged in this order:

```
1. config/environment.yaml       (Global defaults)
   ↓
2. sites/states/{state}/config.yaml    (State-level overrides)
   ↓
3. sites/states/{state}/{county}/config.yaml  (County-specific)
   ↓
4. .env                          (Secrets)
```

## Execution Methods

### Method 1: Direct Module Execution
```bash
python -m states.california.los_angeles.run
```
- Runs `run.py` in the county directory
- Self-contained, no external dependencies
- Good for debugging

### Method 2: CLI
```bash
python -m cli.main run california/los_angeles
```
- Centralized execution point
- Consistent interface
- Easier to add features (dry-run, verbose, etc.)

### Method 3: Scheduler Scripts
```bash
./scheduler/scripts/run_all.sh
```
- Batch execution
- Cron-ready
- State or county grouping

## Testing Strategy

### Unit Tests (`tests/unit/`)
Test core framework components in isolation:
- Browser creation
- Proxy rotation
- Backend client
- Utilities

### Integration Tests (`tests/integration/`)
Test component interactions:
- Scraper → Parser → Serializer pipeline
- Backend submission
- End-to-end flows

### County Tests (`tests/states/`)
Test county-specific logic:
- Selector accuracy
- Parser correctness
- Serializer output format

## Scalability

Adding a new state/county is straightforward:

1. **Create directory**: `states/new_state/new_county/`
2. **Copy template**: Use existing county as template
3. **Customize**: Update config, selectors, scraper logic
4. **Test**: Run independently to verify
5. **Deploy**: Add to scheduler if needed

No changes to core framework required.

## Extension Points

### Adding New Features

1. **New proxy provider**: Extend `core/proxy/provider.py`
2. **New backend**: Extend `core/backend/client.py`
3. **New wait strategy**: Add to `core/waits.py`
4. **New retry logic**: Update `core/retries.py`

### Customizing Behavior

1. **Override base methods**: Each county can override `BaseScraper` methods
2. **Add hooks**: Insert custom logic in `run.py`
3. **Custom serializers**: Implement county-specific formatting

## Benefits of This Architecture

1. **Isolation**: Failures in one county don't affect others
2. **Independence**: Each scraper runs standalone
3. **Clarity**: Clear file organization mirrors execution flow
4. **Maintainability**: Easy to find and update county-specific code
5. **Testability**: Each component can be tested independently
6. **Scalability**: Linear growth - add counties without complexity
7. **Flexibility**: Easy to customize per-county without affecting others
