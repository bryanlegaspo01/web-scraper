# Calhoun County, FL - Surplus Scraper

## Overview

This modular scraper extracts Tax Deed Surplus records from the Calhoun County Clerk website and enriches each record with detailed parcel information from the Schneider Corp (Beacon) Property Appraiser site.

## Architecture

To bypass aggressive anti-bot measures, including Cloudflare Turnstile and ZoomInfo telemetry, this scraper utilizes a **Context Isolation Strategy**:

1.  **List Extraction**: Scrapes all initial data and detail URLs from the Clerk's list in a single main page.
2.  **Tab Isolation**: Opens a completely new browser tab for every individual Beacon URL to prevent session tracking.
3.  **Automatic Cleanup**: Closes each tab immediately after data extraction to reset fingerprints and clear session traces.

## Requirements

- **Playwright**: Browser automation engine.
- **BeautifulSoup4**: HTML parsing.
- **Headed Mode**: Required to solve initial human verification challenges.

## Execution

Run the scraper from the project root directory using:

```
python -m sites.states.florida.calhoun.run
```

## Critical: The Human Handshake

Because Calhoun County utilizes Cloudflare Turnstile, the following manual steps are required on the first card of every run:

1.  **Start the script**: A headed Chromium window will appear.
2.  **Observe the first tab**: When the script opens the first Beacon Appraiser page, you may see a "Verifying you are human" spinner.
3.  **Manual Interaction**:
    - Do **not** move the mouse while the spinner is active.
    - Once the "Terms and Conditions" splash screen appears, **manually click "Agree"**.
4.  **Automation Takeover**: After you click "Agree," the session cookie is established. The script will automatically handle the remaining cards in fresh tabs without requiring further interaction.

## Data Output

- **Path**: `data/florida/calhoun/data.json`
- **Structure**:
  - `clerk_data`: File #, Parcel ID, Owner, Sale Date, Balance, etc.
  - `parcel_summary`: Detailed Appraiser data (Acres, Land Value, Building Value, etc.).

## Troubleshooting

- **Timeout Errors**: If you have a slow connection, increase the timeout value in `run.py` (currently set to 25 seconds for element selection).
- **Blocked IP**: If you hit an infinite "Verifying" loop that does not resolve even with a manual click, wait 15 minutes before restarting to allow the Cloudflare "heat" to cool down.
