import os
import csv
import logging
from urllib.parse import urljoin
from playwright.sync_api import sync_playwright, TimeoutError

from config import (
    BASE_URL,
    EMAIL,
    PASSWORD,
    OUTPUT_DIR,
    OUTPUT_FILE,
    DEFAULT_TIMEOUT,
    SLOW_MO
)


class ExcessEliteScraper:

    def __init__(self, selected_states=None):
        self.results = []
        self.processed_records = set()
        self.selected_states = (
            [s.lower() for s in selected_states]
            if selected_states else None
        )

        self.setup_logging()
        self.load_existing_results()

    # ============================================================
    # LOGGING
    # ============================================================

    def setup_logging(self):
        os.makedirs("logs", exist_ok=True)

        logging.basicConfig(
            filename="logs/scraper.log",
            level=logging.INFO,
            format="%(asctime)s | %(levelname)s | %(message)s"
        )

        self.logger = logging.getLogger("scraper")

    # ============================================================
    # LOAD EXISTING RESULTS (RESUME SAFE)
    # ============================================================

    def load_existing_results(self):
        filepath = os.path.join(OUTPUT_DIR, OUTPUT_FILE)

        if not os.path.exists(filepath):
            return

        with open(filepath, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                key = (row["state"], row["county"])
                self.processed_records.add(key)
                self.results.append(row)

        self.logger.info(f"Loaded {len(self.results)} existing records.")

    # ============================================================
    # FILTER STATES
    # ============================================================

    def filter_states(self, state_urls):
        if not self.selected_states:
            return state_urls

        filtered = []

        for url in state_urls:
            state_slug = url.rstrip("/").split("/")[-1].lower()
            if state_slug in self.selected_states:
                filtered.append(url)

        print(f"Filtered states: {len(filtered)} match(es)")
        return filtered

    # ============================================================
    # ADD RESULT
    # ============================================================

    def add_result(self, state, county):

        key = (state, county)

        if key in self.processed_records:
            return

        record = {
            "state": state,
            "county": county,
            "lead_type": "Tax Data"
        }

        self.results.append(record)
        self.processed_records.add(key)

    # ============================================================
    # MAIN
    # ============================================================

    def run(self):

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=False, slow_mo=SLOW_MO)
            context = browser.new_context()
            context.set_default_navigation_timeout(180000)

            page = context.new_page()
            page.set_default_timeout(DEFAULT_TIMEOUT)

            try:
                self.login(page)
                self.navigate_to_nation_reports(page)

                state_urls = self.collect_state_urls(page)
                state_urls = list(dict.fromkeys(state_urls))
                state_urls = self.filter_states(state_urls)

                for index, state_url in enumerate(state_urls, start=1):
                    print(f"\n=== State {index}/{len(state_urls)} ===")
                    self.process_state(page, state_url)
                    self.save_to_csv()

                print("\nScraper completed successfully.")

            except KeyboardInterrupt:
                print("\nInterrupted — progress saved safely.")
                self.logger.warning("Scraper interrupted by user.")

            finally:
                self.save_to_csv()
                browser.close()

    # ============================================================
    # LOGIN
    # ============================================================

    def login(self, page):

        page.goto(BASE_URL)
        page.wait_for_load_state("networkidle")

        page.locator("a[href='login']").click()
        page.wait_for_load_state("networkidle")

        page.fill("input[type='email']", EMAIL)
        page.fill("input[type='password']", PASSWORD)
        page.locator("input[type='submit'][value='Log in']").click()

        page.wait_for_selector("span:has-text('Reports')")

    # ============================================================
    # NAVIGATION
    # ============================================================

    def navigate_to_nation_reports(self, page):
        page.goto(urljoin(BASE_URL, "/nation-listing"))
        page.wait_for_selector("div.grid", timeout=60000)

    # ============================================================
    # COLLECT STATE URLS
    # ============================================================

    def collect_state_urls(self, page):
        links = page.locator("div.grid a")
        urls = []

        for i in range(links.count()):
            href = links.nth(i).get_attribute("href")
            if href:
                urls.append(urljoin(BASE_URL, href))

        return urls

    # ============================================================
    # PROCESS STATE
    # ============================================================

    def process_state(self, page, state_url):

        page.goto(state_url)
        page.wait_for_load_state("networkidle")
        page.wait_for_selector("div.county-card", timeout=60000)

        # Extract state name
        header = page.locator("h1")
        if header.count() > 0:
            state_name = header.first.inner_text().strip()
        else:
            state_name = state_url.rstrip("/").split("/")[-1].title()

        counties = page.locator("div.county-card").filter(
            has=page.locator("a.block.group")
        )

        for i in range(counties.count()):
            card = counties.nth(i)

            county_name = card.locator("h3").inner_text().strip()

            if (state_name, county_name) in self.processed_records:
                continue

            lead_locator = card.locator("p:has-text('Lead')")
            if lead_locator.count() == 0:
                continue

            lead_text = lead_locator.inner_text()
            if "1 Lead" not in lead_text:
                continue

            href = card.locator("a.block.group").first.get_attribute("href")
            if not href:
                continue

            county_url = urljoin(BASE_URL, href)

            with page.context.new_page() as county_page:
                self.process_county(
                    county_page,
                    state_name,
                    county_name,
                    county_url
                )

    # ============================================================
    # PROCESS COUNTY (ONLY TAX SALE LEADS)
    # ============================================================

    def process_county(self, page, state, county, county_url):

        try:
            page.goto(county_url)
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(1200)

            title_locator = page.locator("h3").first

            if title_locator.count() == 0:
                return

            title_text = title_locator.inner_text().strip().lower()

            if "tax sale leads" in title_text:
                self.add_result(state, county)
                print(f"  {state} - {county} → Tax Data")

        except TimeoutError:
            return

        except Exception as e:
            self.logger.error(f"Error processing {county}: {e}")

    # ============================================================
    # SAVE CSV
    # ============================================================

    def save_to_csv(self):

        os.makedirs(OUTPUT_DIR, exist_ok=True)
        filepath = os.path.join(OUTPUT_DIR, OUTPUT_FILE)

        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=["state", "county", "lead_type"]
            )
            writer.writeheader()
            writer.writerows(self.results)

        self.logger.info(f"Saved {len(self.results)} records.")
