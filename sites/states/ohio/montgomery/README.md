# Montgomery County, Ohio — Excess Funds Scraper

Scrapes excess funds (surplus) case data from Montgomery County's court and parcel portals, then saves results as **JSON** and **CSV**.

---

## Requirements

### Python dependencies

Install the standard project requirements:

```bash
pip install -r requirements.txt
```

Then install `patchright` separately (not in `requirements.txt`):

```bash
pip install patchright
patchright install msedge
```

### VPN extension

Make sure you have a VPN extension installed in your normal Edge browser. The scraper will launch Edge with your real profile so all your extensions are available.

---

## How to Run

### Step 1 — Close Edge and run the scraper

Make sure to close any open Edge windows first (the script will also force-kill Edge to release the profile lock).

From the repo root, run:

```bash
python sites/states/ohio/montgomery/run.py
```

The script will automatically:

1. Kill any running Edge instances
2. Launch Edge with your real user profile and CDP remote debugging enabled
3. Open both portal websites in separate tabs:
   - **Court Search:** `https://pro.mcohio.org/`
   - **Parcel Search:** `https://www.mcrealestate.org/search/commonsearch.aspx?mode=parid`

### Step 2 — Enable your VPN

After Edge opens, the script will pause with this message:

```
============================================================
  Edge is open with your extensions (including VPN).
  Please enable your VPN extension now.

  When your VPN is connected, press ENTER to continue ...
============================================================
```

Click your VPN extension in Edge, connect it, then go back to the terminal and press **Enter**.

### Step 3 — Scraping runs automatically

The scraper will:

1. Download the Excess Funds PDF from the Clerk of Courts website
2. Extract all case numbers and surplus amounts from the PDF
3. Search each case number on the court portal (`pro.mcohio.org`)
4. Pull case details and defendant info from the case detail and Service tabs
5. Look up the parcel number on the real estate portal (`mcrealestate.org`) to get mailing address and latest sale data
6. Skip any cases already saved in the output files (resume-safe)
7. Save all collected records incrementally on `Ctrl+C` or when finished

---

## Configuration

All settings are in `config.yaml`:

| Setting                 | Description                                                                              |
| ----------------------- | ---------------------------------------------------------------------------------------- |
| `browser.cdp_url`       | CDP endpoint (default: `http://localhost:9222`)                                          |
| `browser.edge_path`     | Path to `msedge.exe` (auto-detected for most installs)                                   |
| `browser.user_data_dir` | Path to your Edge profile directory (default: `%LOCALAPPDATA%\Microsoft\Edge\User Data`) |
| `browser.timeout`       | Page load timeout in seconds                                                             |
| `pdf_url`               | URL of the Excess Funds PDF                                                              |
| `court_search_url`      | Court portal URL                                                                         |
| `parcel_search_url`     | Parcel search portal URL                                                                 |

---

## Output

Results are saved to:

| Format | Path                                    |
| ------ | --------------------------------------- |
| JSON   | `data/ohio/montgomery/json/output.json` |
| CSV    | `data/ohio/montgomery/csv/output.csv`   |

Output directories are created automatically if they don't exist.

---

## Notes

- **Do not close** the Edge window while the scraper is running — it attaches to your live session.
- The scraper uses randomized mouse movement and typing delays to behave like a human browser.
- If you press `Ctrl+C`, any records collected so far are saved before exiting.
- Already-completed cases (present in the output file) are skipped automatically on subsequent runs.
- Edge is launched with your real profile, so all your extensions, cookies, and browsing history are available.
