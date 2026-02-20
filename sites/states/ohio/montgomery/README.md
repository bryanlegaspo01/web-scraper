# Montgomery County, Ohio — Excess Funds Scraper

Scrapes excess funds (surplus) case data from Montgomery County's court and parcel portals, then saves results as **JSON** and **CSV**.

> **WARNING: All sites being used in this scraping tool have aggressive bot detection and IP blocking.**
> Failing to follow these instructions carefully may result in your IP address being blocked from accessing the sites entirely.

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

---

## How to Run

### Step 1 — Launch Edge with remote debugging

Open a powershell terminal and run:

```powershell
& "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe" --remote-debugging-port=9222
```

This starts a persistent Edge session the scraper can attach to via CDP on `http://localhost:9222`.

Make sure all other Edge browser are closed (you can double check in Task Manager)

---

### Step 2 — Manually open both portals in that Edge window

**Before opening the URLs**, make sure you have one of the following active in the Edge session:

- **Decodo proxy extension** — install and enable it in Edge, then confirm it is connected before proceeding

or

- **VPN** — connect to a VPN at the system level before launching Edge in Step 1

This is required because both portals detect and block automated traffic. Having a proxy or VPN active masks your real IP, and opening the pages avoids the initial bot-detection fingerprinting that would otherwise trigger a block.

Once your proxy or VPN is active, navigate to both URLs manually in the Edge window — **one URL per tab**:

| Portal        | URL                                                              |
| ------------- | ---------------------------------------------------------------- |
| Court Search  | https://pro.mcohio.org/                                          |
| Parcel Search | https://www.mcrealestate.org/search/commonsearch.aspx?mode=parid |

> The scraper will reuse whichever tabs are already open on these domains.

---

### Step 3 — Run the scraper

From the repo root, run:

```bash
python sites/states/ohio/montgomery/run.py
```

The scraper will:

1. Download the Excess Funds PDF from the Clerk of Courts website
2. Extract all case numbers and surplus amounts from the PDF
3. Search each case number on the court portal (`pro.mcohio.org`)
4. Pull case details and defendant info from the case detail and Service tabs
5. Look up the parcel number on the real estate portal (`mcrealestate.org`) to get mailing address and latest sale data
6. Skip any cases already saved in the output files (resume-safe)
7. Save all collected records incrementally on `Ctrl+C` or when finished

---

## Output

Case Num | Parcel Id | Address | Old owner | Surplus funds | Sale amount |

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
- The `config.yaml` file controls the CDP endpoint, output paths, and timeout settings.
