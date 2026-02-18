"""
Playwright Mortgage Scraper
Role: Python Automation Engineer

Features:
- Secure login using environment variables
- Human-like browser behavior
- Real Chrome channel (less detection)
- Argument selection (--all or --states)
- Mortgage Data navigation
- Filters counties with exactly 1 lead lists
- CSV export

Run:
1. pip install playwright pandas
2. playwright install
3. set EMAIL=your_email
   set PASSWORD=your_password
4. python scraper.py --all
   OR
   python scraper.py --states Arizona,Texas
"""

import os
import time
import random
import argparse
from typing import List, Dict

import pandas as pd
from playwright.sync_api import sync_playwright

# ==========================
# CONFIG
# ==========================

BASE_URL = "https://excesselite.com/"
LOGIN_URL = "https://excesselite.com/login"

EMAIL = os.getenv("EMAIL")
PASSWORD = os.getenv("PASSWORD")

if not EMAIL or not PASSWORD:
    raise Exception("❌ EMAIL or PASSWORD environment variables not set")

OUTPUT_FILE = "mortgage_leads.csv"

CUSTOM_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/122.0.0.0 Safari/537.36"
)

# ==========================
# UTIL
# ==========================

def human_delay(min_s=1.0, max_s=2.5):
    time.sleep(random.uniform(min_s, max_s))


# ==========================
# ARGUMENTS
# ==========================

def parse_args():
    parser = argparse.ArgumentParser(description="Mortgage Lead Scraper")

    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--all", action="store_true", help="Scrape all states")
    group.add_argument(
        "--states",
        type=str,
        help="Comma-separated state names (example: Arizona,Texas)"
    )

    return parser.parse_args()


# ==========================
# LOGIN
# ==========================

def login(page):

    print("[+] Opening login page...")
    page.goto(LOGIN_URL, wait_until="domcontentloaded", timeout=90000)

    page.wait_for_selector("input[name='user[email]']", timeout=60000)
    page.wait_for_selector("input[name='user[password]']", timeout=60000)

    page.fill("input[name='user[email]']", EMAIL)
    human_delay()

    page.fill("input[name='user[password]']", PASSWORD)
    human_delay()

    page.click("input[type='submit']")

    page.wait_for_load_state("domcontentloaded", timeout=90000)
    human_delay(2, 3)

    if "login" in page.url.lower():
        raise Exception("❌ Login failed")

    print("[+] Login successful")


# ==========================
# GET STATES
# ==========================

def get_all_states(page):

    print("[+] Loading homepage...")
    page.goto(BASE_URL, wait_until="domcontentloaded", timeout=90000)
    human_delay(3, 4)

    page.wait_for_selector("a[href^='/board_data/']", timeout=60000)

    state_elements = page.locator("a[href^='/board_data/']")
    count = state_elements.count()

    print(f"[+] Raw state elements found: {count}")

    states = []

    for i in range(count):
        el = state_elements.nth(i)
        href = el.get_attribute("href")

        if not href:
            continue

        state_name = href.split("/board_data/")[1].split("?")[0]
        full_url = "https://excesselite.com" + href

        states.append((state_name, full_url))

    states = list(dict.fromkeys(states))

    print(f"[+] Unique states found: {len(states)}")
    return states


# ==========================
# CATEGORY
# ==========================

def open_mortgage_category(page):

    page.wait_for_selector("text=Mortgage Data", timeout=60000)
    page.click("text=Mortgage Data")
    human_delay(2, 3)

    page.wait_for_selector("div[data-target='search.item']", timeout=60000)


# ==========================
# SCRAPE COUNTIES
# ==========================

def scrape_counties(page) -> List[Dict]:

    results = []

    page.wait_for_selector("div[data-target='search.item']", timeout=60000)
    cards = page.locator("div[data-target='search.item']")
    count = cards.count()

    print(f"[+] Found {count} county items")

    for i in range(count):
        card = cards.nth(i)

        try:
            county_name = card.locator("h3").first.inner_text().strip()
            lead_text = card.locator("p").first.inner_text().strip().lower()
            lead_link = card.locator("a").first.get_attribute("href")

            if "1 lead" in lead_text:

                if lead_link.startswith("http"):
                    full_link = lead_link
                else:
                    full_link = "https://excesselite.com" + lead_link

                results.append({
                    "County": county_name,
                    "Lead Count": 1,
                    "Lead Link": full_link
                })

        except Exception:
            continue

    return results


# ==========================
# SAVE
# ==========================

def save_to_csv(data: List[Dict]):

    df = pd.DataFrame(data)

    if not df.empty:
        df = df[["State", "County", "Lead Count", "Lead Link"]]
        df.to_csv(OUTPUT_FILE, index=False)
        print(f"[+] Saved: {OUTPUT_FILE}")
    else:
        print("[-] No matching counties found")


# ==========================
# MAIN
# ==========================

def main():

    args = parse_args()

    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=False,
            channel="chrome",
            slow_mo=50
        )

        context = browser.new_context(
            user_agent=CUSTOM_USER_AGENT,
            viewport={"width": 1280, "height": 800}
        )

        page = context.new_page()
        all_data = []

        # LOGIN
        login(page)

        # GET STATES
        all_states = get_all_states(page)

        # FILTER STATES
        if args.all:
            states = all_states
        else:
            selected = [s.strip().lower() for s in args.states.split(",")]
            states = [
                (name, link)
                for name, link in all_states
                if name.lower() in selected
            ]

        if not states:
            raise Exception("❌ No matching states found")

        # LOOP STATES
        for state_name, state_link in states:
            print(f"\n[STATE] {state_name}")

            try:
                page.goto(state_link, wait_until="domcontentloaded", timeout=90000)
                human_delay(2, 3)

                open_mortgage_category(page)
                human_delay(2, 3)

                data = scrape_counties(page)

                for item in data:
                    item["State"] = state_name

                all_data.extend(data)

            except Exception as e:
                print(f"[ERROR] {state_name}: {e}")
                continue

        save_to_csv(all_data)

        human_delay(3, 5)
        browser.close()


# ==========================
# ENTRY POINT
# ==========================

if __name__ == "__main__":
    main()

def run_playwright_scraper():
    main()
