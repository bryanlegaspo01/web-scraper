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

## Hourly ExcessElite on DigitalOcean App Platform

Use scheduled App Platform jobs to run the ExcessElite middleware:

- one hourly job per state (`0 * * * *`, UTC), and
- one all-states job every 4 days at midnight UTC (`0 0 */4 * *`, UTC).

Single-state command:

```bash
python sites/excesselite/run.py --state ohio --headless
```

Hourly one-state command (used by scheduler jobs):

```bash
bash scheduler/scripts/run_excesselite_hourly.sh ohio
```

All-states command (used by `excesselite-all-states` job):

```bash
bash scheduler/scripts/run_excesselite_hourly.sh
```

App Platform template:

- `.do/app.yaml` contains one `jobs` entry per state (for example `excesselite-ohio-hourly`) with:
  - `kind: SCHEDULED`
  - `schedule.cron: "0 * * * *"`
  - `schedule.time_zone: UTC`
  - `run_command: bash scheduler/scripts/run_excesselite_hourly.sh <state>`
- `.do/app.yaml` also contains `excesselite-all-states` with:
  - `kind: SCHEDULED`
  - `schedule.cron: "0 0 */4 * *"`
  - `schedule.time_zone: UTC`
  - `run_command: bash scheduler/scripts/run_excesselite_hourly.sh`

Logging and overlap behavior:

- DigitalOcean captures stdout/stderr in the App Platform Logs dashboard.
- File logs are written to `logs/excesselite_middleware.log`.
- Overlapping runs are prevented with per-state lock files such as `logs/excesselite/excesselite_ohio.lock`.
- The all-states run uses `logs/excesselite/excesselite_hourly.lock`.

### doctl runbook (validate, deploy, verify)

```bash
# 1) Authenticate (if needed)
doctl auth init

# 2) Validate app spec
doctl apps spec validate .do/app.yaml

# 3) Create app from spec (first deployment)
doctl apps create --spec .do/app.yaml

# 4) Or update an existing app
doctl apps list
doctl apps update <APP_ID> --spec .do/app.yaml

# 5) Check scheduled job runtime logs
doctl apps logs <APP_ID> --type run --follow

# 6) Optional: trigger a manual run for smoke test from app console
# (run command)
bash scheduler/scripts/run_excesselite_hourly.sh
```

Smoke-test checklist:

- Confirm per-state job components (for example `excesselite-ohio-hourly`) appear in App Platform.
- Confirm per-state schedule is `0 * * * *` and timezone is `UTC`.
- Confirm `excesselite-all-states` schedule is `0 0 */4 * *` and timezone is `UTC`.
- Confirm logs include `STATE_RESULT` lines per state.
- Confirm overlap skip message appears if two runs collide.
## Surplus API Backend (ExcessElite Phase 1)

ExcessElite middleware now supports direct backend submission to the Surplus API:

- Preflight: `GET /leads`
- Batch write: `POST /leads/batch`
- Fallback write: `POST /leads` (per-row when batch fails)

Configure `config/backend.yaml` and environment variables:

1. Create folder: `site/states/{state}/{county}/`
2. Copy template files from existing county
3. Implement scraper.py, selectors.py, parser.py
4. Configure config.yaml and schema.json
5. Test with `python -m states.{state}.{county}.run`




## 🛠 Major Changes Implemented

* **Dockerization (The "Gold Standard")**: We created a `Dockerfile` and `docker-compose.yml` that package the Python code, all 50+ libraries, and Playwright browsers into a single isolated "box".
* **Persistent SQLite JobStore**: We replaced temporary in-memory storage with a `jobs.db` file. This acts as a permanent filing cabinet on your host machine that Docker accesses to save data persistently.
* **Dependency Conflict Resolution**: Downgraded `pandas` to version `2.2.0` to resolve a major Python 3.10 conflict, ensuring successful builds on the Playwright Linux image.
* **API Security & Keys**: Implemented a security gate using `X-API-Key` headers and a management script (`manage_keys.py`) to control scrape triggers.

---

## 🐳 Project Setup & Docker Guide

### 1. Installation
1.  **Download Docker**: Visit the official Docker website and download the **Docker Desktop for Windows (AMD64)** installer.
2.  **Install & Restart**: Run the installer with default settings and **restart your computer** when prompted.
3.  **Update WSL (If needed)**: If prompted by Docker, open **PowerShell as Administrator** and run:
    ```powershell
    wsl --update
    ```

### 2. Initializing the Project
Before starting for the first time, ensure the database file exists so Docker handles it correctly:

1.  **Create the Database File**: In your project root folder, create a new empty file named exactly `jobs.db`.
2.  **Start the System**: Open your terminal in the project folder and run:
    ```powershell
    docker compose up -d
    ```
    *(The `-d` flag runs the container in "detached" mode in the background.)*

### 3. Generating Your Access Key
To use the API, you must generate a "secret key":
```powershell
docker compose exec api env PYTHONPATH=. python api/manage_keys.py create --name "YOUR NAME" --owner "YOUR NAME"


### 4. Testing the API
Open the Control Panel: Navigate to http://localhost:8000/docs in your browser.

Start a Scrape (POST):

Expand the POST /api/v1/scrape/... section.

Click "Try it out".

Enter the state, county, and your API Key.

Set "webhook_url": null in the request body if not using a webhook.

Execute and save the job_id from the response.

Check Results (GET):

Expand the GET /api/v1/jobs/{job_id} section.

Paste your job_id and API Key.

Execute to view progress and leads.


5. Essential Commands

docker compose down,			"Stops the API and ""unplugs"" everything safely."
docker compose up -d,			Starts the API in the background.
docker compose logs -f api,	    "Shows you the ""live"" notes/errors from the scraper."
docker volume prune -f,		    "Cleans up the ""invisible"" storage if Docker feels slow."
docker compose restart api, 	The "Reboot." Quickly refreshes the API if it feels stuck.
docker compose ps,			    The "Status Check." Confirms the API is currently "Up" and running.
- `BACKEND_API_URL` (example: `https://surplus-db-mw-9biyd.ondigitalocean.app/api`)
- `BACKEND_API_KEY`
- `api_key_header` defaults to `x-api-key`
- `use_batch` defaults to `true`
- `batch_size` defaults to `100`
- `dedupe_enabled` defaults to `true`
- `placeholder_policy` defaults to `autofill`
