cd sites/states/arizona/yuma && python run.py# Scraping Server

Modular scraping workspace organized by state/county collectors and enrichment scrapers.

## Scraper Modules and Data Produced

### State/County Scrapers (`sites/states/**`)

Current county scrapers follow this pattern:

- `run.py`: entry point that loads config and runs scrape -> parse -> serialize.
- `scraper.py`: browser navigation layer (`BaseScraper` implementations).
- `parser.py`: converts raw HTML/page source to normalized dictionaries (`BaseParser` implementations).
- `serializer.py`: final output shape formatter.
- `schema.json`: expected data contract.

Current data shapes by county:

- `california/los_angeles`: returns `{"county":"los_angeles","state":"california","items":[]}` (template scraper/parser currently return empty items).
- `california/san_francisco`: returns `{"items":[]}` (template implementation).
- `florida/miami_dade`: returns `{"items":[]}` (template implementation).
- `florida/polkcountyscraper`: returns `{"items":[...]}` with fields:
  - `sale_date`
  - `tax_deed_number`
  - `certificate_number`
  - `amount_available`
  - `previous_owner`
  - `property_id`
  - also writes `output.json` from `run.py`.

### ExcessElite Scrapers (`sites/excesselite`)

Active production scraper flow uses `run.py` -> `scrapers/middleware_scraper.py` and produces:

- `excesselite_intersection_targets.csv`
- `excesselite_audit.csv`
- `excesselite_audit.json`
- `excesselite_leads.csv`
- `excesselite_storage_state.json` (session reuse)

Supporting collectors:

- `scrapers/taxdatascraper.py`: tax lead-list discovery by state/county.
- `scrapers/mortgageLeadScraper.py`: mortgage lead-list discovery by state/county.
- `scrapers/middleware_scraper.py`: intersects both lists, audits results, and scrapes lead-level details.

## Process Flowchart

```mermaid
flowchart TD
    A[Select scraper run target] --> B{Scraper family}
    B -->|State/County| C[run.py]
    C --> D[scraper.py scrape()]
    D --> E[parser.py parse()]
    E --> F[serializer.py serialize()]
    F --> G[Structured county payload]

    B -->|ExcessElite| H[run.py -> middleware_scraper main()]
    H --> I[Login/session bootstrap]
    I --> J[taxdatascraper collect_tax_records]
    I --> K[mortgageLeadScraper collect_mortgage_records]
    J --> L[Normalize and intersect state/county keys]
    K --> L
    L --> M[Write targets + audit artifacts]
    M --> N[Scrape lead detail pages/CSV]
    N --> O[Write excesselite_leads.csv]
```

## Running a Site

```bash
# Example county
python -m sites.states.california.los_angeles.run

# ExcessElite middleware (from sites/excesselite)
python run.py --state ohio georgia --dry-run
```

## Surplus API Backend (ExcessElite Phase 1)

ExcessElite middleware now supports direct backend submission to the Surplus API:

- Preflight: `GET /leads`
- Batch write: `POST /leads/batch`
- Fallback write: `POST /leads` (per-row when batch fails)

Configure `config/backend.yaml` and environment variables:

- `BACKEND_API_URL` (example: `https://surplus-db-mw-9biyd.ondigitalocean.app/api`)
- `BACKEND_API_KEY`
- `api_key_header` defaults to `x-api-key`
- `use_batch` defaults to `true`
- `batch_size` defaults to `100`
- `dedupe_enabled` defaults to `true`
- `placeholder_policy` defaults to `autofill`
