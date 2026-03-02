import argparse
import csv
import os
import random
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from playwright.sync_api import sync_playwright

try:
    from config import (
        BASE_URL,
        DEFAULT_TIMEOUT,
        EMAIL,
        LOGIN_URL,
        OUTPUT_DIR,
        PASSWORD,
        SLOW_MO,
    )
except ModuleNotFoundError:
    project_dir = Path(__file__).resolve().parent.parent
    if str(project_dir) not in sys.path:
        sys.path.append(str(project_dir))
    from config import (
        BASE_URL,
        DEFAULT_TIMEOUT,
        EMAIL,
        LOGIN_URL,
        OUTPUT_DIR,
        PASSWORD,
        SLOW_MO,
    )

OUTPUT_FILE = "mortgage_leads.csv"
OUTPUT_PATH = os.path.join(OUTPUT_DIR, OUTPUT_FILE)

CUSTOM_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/122.0.0.0 Safari/537.36"
)


def human_delay(min_s: float = 1.0, max_s: float = 2.5) -> None:
    time.sleep(random.uniform(min_s, max_s))


def _require_credentials() -> Tuple[str, str]:
    if not EMAIL or not PASSWORD:
        raise ValueError(
            "Missing SCRAPER_EMAIL or SCRAPER_PASSWORD environment variables."
        )
    return EMAIL, PASSWORD


def parse_args():
    parser = argparse.ArgumentParser(description="Mortgage Lead Scraper")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--all", action="store_true", help="Scrape all states")
    group.add_argument(
        "--states",
        type=str,
        help="Comma-separated state names (example: Arizona,Texas)",
    )
    parser.add_argument(
        "--headless",
        action=argparse.BooleanOptionalAction,
        default=False,
        help="Run browser headless (use --no-headless for visible mode).",
    )
    return parser.parse_args()


def login(page) -> None:
    email, password = _require_credentials()
    print("[mortgage] opening login page...")
    page.goto(LOGIN_URL, wait_until="domcontentloaded", timeout=90000)

    if "login" not in page.url.lower():
        print("[mortgage] already logged in")
        return

    page.wait_for_selector(
        "input[name='user[email]'], input[type='email']", timeout=60000
    )
    page.wait_for_selector(
        "input[name='user[password]'], input[type='password']", timeout=60000
    )

    page.fill("input[name='user[email]'], input[type='email']", email)
    human_delay(0.2, 0.5)
    page.fill("input[name='user[password]'], input[type='password']", password)
    human_delay(0.2, 0.5)
    page.click("input[type='submit']")
    page.wait_for_load_state("networkidle", timeout=90000)

    if "login" in page.url.lower():
        raise RuntimeError("Login failed in mortgage scraper.")
    print("[mortgage] login successful")


def get_all_states(page) -> List[Tuple[str, str]]:
    page.set_default_timeout(DEFAULT_TIMEOUT)
    page.goto(BASE_URL, wait_until="domcontentloaded", timeout=90000)
    page.wait_for_selector("a[href^='/board_data/']", timeout=60000)

    state_elements = page.locator("a[href^='/board_data/']")
    states: List[Tuple[str, str]] = []
    for i in range(state_elements.count()):
        element = state_elements.nth(i)
        href = element.get_attribute("href")
        if not href:
            continue
        state_name = href.split("/board_data/")[1].split("?")[0]
        full_url = f"{BASE_URL.rstrip('/')}{href}"
        states.append((state_name, full_url))
    return list(dict.fromkeys(states))


def open_mortgage_category(page) -> None:
    page.wait_for_selector("text=Mortgage Data", timeout=60000)
    page.click("text=Mortgage Data")
    page.wait_for_selector("div[data-target='search.item']", timeout=60000)


def scrape_counties(page, state_name: str) -> List[Dict]:
    results: List[Dict] = []
    page.wait_for_selector("div[data-target='search.item']", timeout=60000)
    cards = page.locator("div[data-target='search.item']")

    for i in range(cards.count()):
        card = cards.nth(i)
        try:
            county_name = card.locator("h3").first.inner_text().strip()
            lead_text = card.locator("p").first.inner_text().strip().lower()
            lead_link = card.locator("a").first.get_attribute("href")

            if "1 lead" not in lead_text:
                continue

            full_link = (
                lead_link
                if lead_link and lead_link.startswith("http")
                else f"{BASE_URL.rstrip('/')}{lead_link or ''}"
            )
            results.append(
                {
                    "state": state_name,
                    "county": county_name,
                    "source": "mortgage",
                    "lead_count": 1,
                    "lead_link": full_link,
                }
            )
        except Exception:
            continue
    return results


def collect_mortgage_records(
    page, selected_states: Optional[List[str]] = None
) -> List[Dict]:
    all_states = get_all_states(page)
    if selected_states:
        selected = {state.strip().lower() for state in selected_states}
        states = [
            (name, link)
            for name, link in all_states
            if name.strip().lower() in selected
        ]
    else:
        states = all_states

    if not states:
        raise ValueError("No matching states found for mortgage collector.")

    seen: Set[Tuple[str, str]] = set()
    all_data: List[Dict] = []

    for state_name, state_link in states:
        print(f"[mortgage] state: {state_name}")
        try:
            page.goto(state_link, wait_until="domcontentloaded", timeout=90000)
            open_mortgage_category(page)
            state_data = scrape_counties(page, state_name=state_name)
            for item in state_data:
                key = (
                    item["state"].casefold().strip(),
                    item["county"].casefold().strip(),
                )
                if key in seen:
                    continue
                seen.add(key)
                all_data.append(item)
        except Exception as exc:
            print(f"[mortgage] error in {state_name}: {exc}")
            continue

    return all_data


def save_to_csv(data: List[Dict]) -> None:
    if not data:
        print("[-] No matching mortgage counties found")
        return

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    fieldnames = ["State", "County", "Lead Count", "Lead Link"]
    with open(OUTPUT_PATH, "w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()
        for item in data:
            writer.writerow(
                {
                    "State": item["state"],
                    "County": item["county"],
                    "Lead Count": item.get("lead_count", ""),
                    "Lead Link": item.get("lead_link", ""),
                }
            )
    print(f"[+] Saved: {OUTPUT_PATH}")


def main():
    args = parse_args()

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            headless=args.headless, slow_mo=SLOW_MO, channel="chrome"
        )
        context = browser.new_context(
            user_agent=CUSTOM_USER_AGENT,
            viewport={"width": 1280, "height": 800},
        )
        page = context.new_page()

        login(page)
        selected_states = (
            None if args.all else [state.strip() for state in args.states.split(",")]
        )
        all_data = collect_mortgage_records(page, selected_states=selected_states)
        save_to_csv(all_data)
        browser.close()


if __name__ == "__main__":
    main()


def run_playwright_scraper():
    main()
