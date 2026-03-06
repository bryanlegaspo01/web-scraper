# ExcessElite Scrapers

Playwright-based scrapers for ExcessElite with a middleware orchestration mode that:

- logs in once per run,
- runs both tax and mortgage county discovery in one browser/context lifecycle,
- computes target counties using the intersection of both sources,
- writes target and audit artifacts for traceability.

## Environment variables

Set credentials only via environment variables:

- `SCRAPER_EMAIL`
- `SCRAPER_PASSWORD`
- `BACKEND_API_URL`
- `BACKEND_API_KEY`

Example (PowerShell):

```powershell
$env:SCRAPER_EMAIL="your-email@example.com"
$env:SCRAPER_PASSWORD="your-password"
$env:BACKEND_API_URL="https://surplus-db-mw-9biyd.ondigitalocean.app/api"
$env:BACKEND_API_KEY="your-api-key"
```

## Install

```bash
pip install playwright python-dotenv
playwright install chromium
```

## Middleware mode (recommended)

Run from `sites/excesselite`:

```bash
python run.py
```

Useful options:

- `--state ohio georgia` optional state filter
- `--dry-run` build outputs only (skip dispatch)
- `--headless` or `--no-headless`
- `--output-dir <repo-root>/output/custom`
- `--storage-state <repo-root>/output/excesselite_storage_state.json`
- `--lock-file <repo-root>/logs/excesselite/excesselite_hourly.lock`
- `--lock-timeout-seconds 7200`

Example dry-run for one state:

```bash
python run.py --state ohio --dry-run --no-headless
```

Example submit run:

```bash
python run.py --state ohio
```

## Middleware outputs

By default, files are written under the repository root `output/` directory:

- `excesselite_intersection_targets.csv` (final target list)
- `excesselite_audit.csv` (flat audit by bucket)
- `excesselite_audit.json` (full structured audit)
- `excesselite_leads.csv` (lead-level rows with property and contact details)
- `excesselite_storage_state.json` (session state cache, if enabled)

Logs are written under the repository root `logs/` directory.

`excesselite_leads.csv` includes:

- `address`
- `owner_name`
- `surplus_fund`
- `sale_amount`
- `contact_information`

Backend submission artifacts:

- `submitted.json` (successful fingerprints and mode metadata)
- `failed.json` (failed payloads and API errors)

## Payload mapping notes (CreateLeadDto)

Middleware maps each lead row into required sections:

- `lead`: source is always `excesselite`, status is `new`, foreclosure type derived or `unknown`
- `case`: case number from row or `UNKNOWN_CASE`
- `property`: address from row or `UNKNOWN ADDRESS`
- `auction`: surplus amount coerced to numeric (fallback `0`)
- `contacts`: always includes one contact, with `first_name` fallback `Unknown`
- `resources`: includes source lead URL when present

If required data is missing, placeholders are auto-filled (`placeholder_policy: autofill`).

## Backend troubleshooting

- `401/403` usually means invalid/missing API key or wrong `api_key_header`.
- Transport/preflight failures fail the run with non-zero exit.
- Row-level validation failures are written to `failed.json` and do not fail the full run.

Buckets in audit artifacts:

- `tax_only`
- `mortgage_only`
- `intersection` (this is the scrape target list)

## Legacy standalone collectors

Tax collector standalone:

```bash
python scrapers/taxdatascraper.py --state ohio georgia --no-headless
```

Mortgage collector standalone:

```bash
python scrapers/mortgageLeadScraper.py --states Ohio,Georgia --no-headless
```

Both standalone scripts continue to use Playwright and `SCRAPER_EMAIL` / `SCRAPER_PASSWORD`.

## DigitalOcean schedule

For App Platform scheduled jobs, run the repository helper:

```bash
bash scheduler/scripts/run_excesselite_hourly.sh ohio
```

Use one scheduled job per state in DigitalOcean. This command runs a single state, writes to state-scoped output (`output/excesselite/<state>`), uses a state lock file (`logs/excesselite/excesselite_<state>.lock`), and writes `STATE_RESULT` log lines.

Per-state schedule: `0 * * * *` (UTC).

All-states scheduled job command:

```bash
bash scheduler/scripts/run_excesselite_hourly.sh
```

All-states schedule: `0 0 */4 * *` (UTC). This mode uses `logs/excesselite/excesselite_hourly.lock` and `output/excesselite_storage_state.json`.

Single-state ad-hoc run:

```bash
python run.py --state ohio --headless
```
