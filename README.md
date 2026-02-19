# Scraping Server

Modular web scraping infrastructure organized by state and county.

## Running a Site

Each site is independently runnable:

```bash
# Run specific county
python -m states.california.los_angeles.run

# Or via CLI
python -m cli.main run california/los_angeles

# Run entire state
python -m cli.main run-state california

# List all sites
python -m cli.main list
```

## Adding a New Site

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
