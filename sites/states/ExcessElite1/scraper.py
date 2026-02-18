"""
ExcessElite Tax Data Scraper - 1 Lead Lists Only
- No county page visits
- Scans all county-card blocks on state page
- Only extracts counties with exactly 1 Lead Lists
- Writes CSV incrementally
"""

import csv
import time
import random
from datetime import datetime
from playwright.sync_api import sync_playwright, TimeoutError

# =====================================
# CONFIG
# =====================================

BASE_URL = "https://excesselite.com"
LOGIN_URL = f"{BASE_URL}/login"
DASHBOARD_URL = f"{BASE_URL}/dashboard"

EMAIL = "vanguardsurplusservices@gmail.com"
PASSWORD = "vDfnLncvVv8vCJ$"

HEADLESS = False
OUTPUT_FILE = f"tax_data_1_leads_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

# =====================================
# UTIL
# =====================================

def human_delay(a=0.5, b=1.5):
    time.sleep(random.uniform(a, b))

# =====================================
# LOGIN
# =====================================

def login(page):
    print("[+] Logging in...")
    page.goto(LOGIN_URL, wait_until="domcontentloaded")
    page.fill("input[name='user[email]']", EMAIL)
    page.fill("input[name='user[password]']", PASSWORD)
    page.click("input[type='submit']")
    page.wait_for_load_state("networkidle")
    human_delay()
    if "login" in page.url.lower():
        raise Exception("Login failed")
    print("[+] Login successful")

# =====================================
# GET STATES
# =====================================

def get_states(page):
    print("[+] Loading dashboard...")
    page.goto(DASHBOARD_URL, wait_until="domcontentloaded")
    page.wait_for_selector("a[href^='/board_data/']", timeout=60000)

    states = page.locator("a[href^='/board_data/']").evaluate_all(
        """els => els.map(el => ({
            name: el.querySelector("h4")?.innerText.trim() || '',
            href: el.getAttribute("href")
        }))"""
    )

    unique_states = []
    seen = set()
    for s in states:
        if s["name"] and s["name"] not in seen:
            seen.add(s["name"])
            unique_states.append(s)
    print(f"[+] Found {len(unique_states)} states")
    return unique_states

# =====================================
# OPEN TAX DATA → LEAD LISTS
# =====================================

def open_lead_list_page(page):
    # Click Tax Data
    tax = page.locator("h3:has-text('Tax Data')")
    if tax.count() == 0:
        return False
    tax.first.click()
    page.wait_for_load_state("domcontentloaded")
    human_delay()

    # Click Lead Lists
    leads = page.locator("p:has-text('Lead Lists')")
    if leads.count() == 0:
        return False
    leads.first.click()
    try:
        page.wait_for_selector("div.county-card", timeout=20000)
    except TimeoutError:
        return False
    human_delay()
    return True

# =====================================
# SCRAPE COUNTIES - 1 LEAD LISTS ONLY
# =====================================

def scrape_counties(page, state_name, writer):
    print(f"    Scanning counties in {state_name}...")

    try:
        page.wait_for_selector("div.county-card", timeout=20000)
    except TimeoutError:
        print("    ⚠ No county cards found")
        return 0

    county_cards = page.locator("div.county-card")
    saved = 0

    for i in range(county_cards.count()):
        card = county_cards.nth(i)

        # Find nested h3 for county name
        h3 = card.locator("h3")
        if h3.count() == 0:
            continue
        county_name = h3.inner_text().strip()

        # Find nested p containing Lead Lists
        p_tag = card.locator("p")
        if p_tag.count() == 0:
            continue
        lead_text = p_tag.inner_text().strip()

        # Check exactly "1 Lead Lists"
        if lead_text != "1 Lead Lists":
            continue

        # Write directly to CSV
        writer.writerow([state_name, county_name, 1, "Tax Data"])
        saved += 1
        print(f"        ✔ {county_name} (1 Lead List)")

    return saved

# =====================================
# MAIN
# =====================================

def main():
    total_saved = 0

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["State", "County", "Lead Count", "Lead Type"])

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=HEADLESS)
            context = browser.new_context()
            page = context.new_page()

            login(page)
            states = get_states(page)

            for state in states:
                state_name = state["name"]
                state_href = state["href"]
                print(f"\n[+] Processing {state_name}")

                try:
                    page.goto(BASE_URL + state_href, wait_until="domcontentloaded")
                    human_delay()

                    if not open_lead_list_page(page):
                        print("    ⚠ No Tax Lead Data")
                        page.goto(DASHBOARD_URL, wait_until="domcontentloaded")
                        human_delay()
                        continue

                    saved = scrape_counties(page, state_name, writer)
                    total_saved += saved

                    # Return to dashboard
                    page.goto(DASHBOARD_URL, wait_until="domcontentloaded")
                    human_delay()

                except Exception as e:
                    print(f"    ⚠ Skipping state due to error: {e}")
                    page.goto(DASHBOARD_URL, wait_until="domcontentloaded")
                    human_delay()

            browser.close()

    print("\n===============================")
    print(f"Total counties with 1 Lead List: {total_saved}")
    print(f"CSV File Created: {OUTPUT_FILE}")
    print("===============================")

if __name__ == "__main__":
    main()
