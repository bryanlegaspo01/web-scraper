    import argparse
    import csv
    import logging
    import os
    import sys
    from pathlib import Path
    from typing import Dict, List, Optional, Set, Tuple
    from urllib.parse import urljoin

    from playwright.sync_api import sync_playwright

    try:
        from config import (
            BASE_URL,
            DEFAULT_TIMEOUT,
            EMAIL,
            LOGIN_URL,
            LOGS_DIR,
            NATION_REPORTS_URL,
            OUTPUT_DIR,
            OUTPUT_FILE,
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
            LOGS_DIR,
            NATION_REPORTS_URL,
            OUTPUT_DIR,
            OUTPUT_FILE,
            PASSWORD,
            SLOW_MO,
        )


    def _require_credentials() -> Tuple[str, str]:
        if not EMAIL or not PASSWORD:
            raise ValueError(
                "Missing SCRAPER_EMAIL or SCRAPER_PASSWORD environment variables."
            )
        return EMAIL, PASSWORD


    def login(page, email: Optional[str] = None, password: Optional[str] = None) -> None:
        user_email = email or EMAIL
        user_password = password or PASSWORD
        if not user_email or not user_password:
            raise ValueError(
                "Missing SCRAPER_EMAIL or SCRAPER_PASSWORD environment variables."
            )

        page.goto(LOGIN_URL, wait_until="domcontentloaded", timeout=90000)
        page.wait_for_load_state("networkidle")

        if "login" not in page.url.lower():
            return

        email_selector = "input[name='user[email]'], input[type='email']"
        password_selector = "input[name='user[password]'], input[type='password']"
        submit_selector = "input[type='submit'][value='Log in'], input[type='submit']"

        page.fill(email_selector, user_email)
        page.fill(password_selector, user_password)
        page.click(submit_selector)
        page.wait_for_load_state("networkidle")

        if "login" in page.url.lower():
            raise RuntimeError("Login failed for ExcessElite tax scraper.")


    def _collect_state_urls(page) -> List[str]:
        links = page.locator("div.grid a")
        urls: List[str] = []
        for i in range(links.count()):
            href = links.nth(i).get_attribute("href")
            if href:
                urls.append(urljoin(BASE_URL, href))
        return list(dict.fromkeys(urls))


    def _filter_state_urls(
        state_urls: List[str], selected_states: Optional[List[str]]
    ) -> List[str]:
        if not selected_states:
            return state_urls
        selected = {state.lower().strip() for state in selected_states}
        return [
            url for url in state_urls if url.rstrip("/").split("/")[-1].lower() in selected
        ]


    def collect_tax_records(
        page, selected_states: Optional[List[str]] = None
    ) -> List[Dict]:
        page.set_default_timeout(DEFAULT_TIMEOUT)
        page.goto(NATION_REPORTS_URL, wait_until="domcontentloaded", timeout=90000)
        page.wait_for_selector("div.grid a", timeout=60000)

        state_urls = _collect_state_urls(page)
        state_urls = _filter_state_urls(state_urls, selected_states)

        records: List[Dict] = []
        seen: Set[Tuple[str, str]] = set()

        for index, state_url in enumerate(state_urls, start=1):
            print(f"[tax] processing state {index}/{len(state_urls)}: {state_url}")
            page.goto(state_url, wait_until="domcontentloaded", timeout=90000)
            page.wait_for_load_state("networkidle")
            page.wait_for_selector("div.county-card", timeout=60000)

            state_locator = page.locator("h1").first
            state_name = (
                state_locator.inner_text().strip()
                if page.locator("h1").count() > 0
                else state_url.rstrip("/").split("/")[-1].title()
            )

            counties = page.locator("div.county-card")
            for i in range(counties.count()):
                card = counties.nth(i)
                county_name = card.locator("h3").first.inner_text().strip()

                lead_locator = card.locator(
                    "p:has-text('Lead List'), p:has-text('Lead Lists')"
                )
                if lead_locator.count() == 0:
                    continue
                lead_text = lead_locator.first.inner_text().strip().lower()
                if "1 lead" not in lead_text:
                    continue

                key = (state_name.casefold().strip(), county_name.casefold().strip())
                if key in seen:
                    continue
                seen.add(key)

                lead_href = ""
                try:
                    if card.locator("a").count() > 0:
                        lead_href = (
                            card.locator("a").first.get_attribute("href") or ""
                        ).strip()
                except Exception:
                    lead_href = ""
                lead_link = urljoin(BASE_URL, lead_href) if lead_href else ""

                records.append(
                    {
                        "state": state_name,
                        "county": county_name,
                        "source": "tax",
                        "lead_type": "Tax Data",
                        "lead_count": 1,
                        "lead_link": lead_link,
                    }
                )
        return records


    class ExcessEliteScraper:
        def __init__(
            self, selected_states: Optional[List[str]] = None, headless: bool = False
        ):
            self.results: List[Dict] = []
            self.processed_records: Set[Tuple[str, str]] = set()
            self.selected_states = (
                [s.lower() for s in selected_states] if selected_states else None
            )
            self.headless = headless

            self.setup_logging()
            self.load_existing_results()

        def setup_logging(self) -> None:
            os.makedirs(LOGS_DIR, exist_ok=True)
            logging.basicConfig(
                filename=os.path.join(LOGS_DIR, "scraper.log"),
                level=logging.INFO,
                format="%(asctime)s | %(levelname)s | %(message)s",
            )
            self.logger = logging.getLogger("tax_scraper")

        def load_existing_results(self) -> None:
            filepath = os.path.join(OUTPUT_DIR, OUTPUT_FILE)
            if not os.path.exists(filepath):
                return
            with open(filepath, newline="", encoding="utf-8") as file_handle:
                reader = csv.DictReader(file_handle)
                for row in reader:
                    state = row.get("state", "").strip()
                    county = row.get("county", "").strip()
                    if not state or not county:
                        continue
                    key = (state.casefold(), county.casefold())
                    self.processed_records.add(key)
                    self.results.append(
                        {
                            "state": state,
                            "county": county,
                            "lead_type": row.get("lead_type", "Tax Data"),
                        }
                    )
            self.logger.info("Loaded %s existing tax records.", len(self.results))

        def add_result(self, state: str, county: str) -> None:
            key = (state.casefold().strip(), county.casefold().strip())
            if key in self.processed_records:
                return
            self.results.append({"state": state, "county": county, "lead_type": "Tax Data"})
            self.processed_records.add(key)
            print(f"✔ {state} - {county} -> Tax Data")

        def run(self) -> None:
            _require_credentials()
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(
                    headless=self.headless, slow_mo=SLOW_MO
                )
                context = browser.new_context()
                context.set_default_navigation_timeout(180000)
                page = context.new_page()

                try:
                    login(page)
                    new_records = collect_tax_records(
                        page, selected_states=self.selected_states
                    )
                    for record in new_records:
                        self.add_result(record["state"], record["county"])
                    print("\nTax scraper completed successfully.")
                except KeyboardInterrupt:
                    print("\nInterrupted. Progress saved safely.")
                    self.logger.warning("Tax scraper interrupted by user.")
                finally:
                    self.save_to_csv()
                    browser.close()

        def save_to_csv(self) -> None:
            os.makedirs(OUTPUT_DIR, exist_ok=True)
            filepath = os.path.join(OUTPUT_DIR, OUTPUT_FILE)
            with open(filepath, "w", newline="", encoding="utf-8") as file_handle:
                writer = csv.DictWriter(
                    file_handle, fieldnames=["state", "county", "lead_type"]
                )
                writer.writeheader()
                writer.writerows(self.results)
            self.logger.info("Saved %s tax records.", len(self.results))


    def _parse_args():
        parser = argparse.ArgumentParser(description="ExcessElite Tax Data Scraper")
        parser.add_argument(
            "--state",
            nargs="*",
            help="Specify state(s) to scrape (example: --state ohio georgia)",
        )
        parser.add_argument(
            "--headless",
            action=argparse.BooleanOptionalAction,
            default=False,
            help="Run browser headless (use --no-headless for visible mode).",
        )
        return parser.parse_args()


    def main():
        args = _parse_args()
        scraper = ExcessEliteScraper(selected_states=args.state, headless=args.headless)
        scraper.run()


    if __name__ == "__main__":
        main()
