import requests
import io
from playwright.sync_api import sync_playwright
from urllib.parse import urljoin
from .parser import CoslParser
from .serializer import CoslSerializer
import yaml
from time import sleep


class CoslScraper:
    def __init__(self, config_file: str) -> None:
        with open(config_file) as f:
            self.config = yaml.safe_load(f)

        self.base_url = self.config["base_url"]
        self.excel_page_url = self.config["excel_page_url"]
        self.headers = self.config.get("headers", {})
        self.timeout = self.config.get("timeout", 30)
        self.max_retries = self.config.get("max_retries", 3)

        self.parser = CoslParser()
        self.serializer = CoslSerializer(self.config["output_file"])

    def fetch_with_retries(self, url: str, stream: bool = False):
        """Fetch URL with retry logic and exponential backoff"""
        for attempt in range(1, self.max_retries + 1):
            try:
                resp = requests.get(
                    url, headers=self.headers, timeout=self.timeout, stream=stream
                )
                if resp.status_code == 200:
                    return resp
                else:
                    print(f"Warning: status {resp.status_code} for {url}")
            except requests.RequestException as e:
                print(f"Attempt {attempt} failed for {url}: {e}")

            if attempt < self.max_retries:
                sleep(2**attempt)

        print(f"Failed to fetch {url} after {self.max_retries} attempts")
        return None

    def find_excel_download_url(self) -> str | None:
        """
        Use Playwright to fully render the Excess page, then locate
        the Excel download link via the 'far fa-file-excel' icon.
        """
        print(f"Visiting page: {self.excel_page_url}")
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(self.excel_page_url, wait_until="networkidle")

            # Locate anchor containing the Excel icon
            anchor = page.query_selector("a:has(i.far.fa-file-excel)")
            href = anchor.get_attribute("href") if anchor else None
            browser.close()

        if not href:
            print("Could not find Excel download link on the page.")
            return None

        return href if href.startswith("http") else urljoin(self.base_url, href)

    def scrape(self):
        excel_url = self.find_excel_download_url()
        if not excel_url:
            print("Aborting: no Excel URL found.")
            return

        print(f"Downloading Excel from: {excel_url}")
        resp = self.fetch_with_retries(excel_url, stream=True)
        if not resp:
            print("Aborting: could not download Excel file.")
            return

        rows = self.parser.parse_excel_bytes(io.BytesIO(resp.content))
        print(f"Parsed {len(rows)} rows from Excel.")

        for row in rows:
            self.serializer.write_row(row)

        print("Done. All rows written to output.")
