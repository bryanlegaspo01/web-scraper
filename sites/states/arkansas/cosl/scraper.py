import requests
from .parser import CoslParser
from .serializer import CoslSerializer
import yaml
from time import sleep
from urllib.parse import urljoin


class CoslScraper:
    def __init__(self, config_file: str) -> None:
        with open(config_file) as f:
            self.config = yaml.safe_load(f)

        self.base_url = self.config["base_url"]
        self.view_base_url = self.config["view_base_url"]
        self.letters = self.config["letters"]
        self.headers = self.config.get("headers", {})
        self.timeout = self.config.get("timeout", 30)  # updated timeout
        self.max_retries = self.config.get("max_retries", 3)

        self.parser = CoslParser()
        self.serializer = CoslSerializer(self.config["output_file"])

    def fetch_with_retries(self, url: str) -> str | None:
        """Fetch URL with retry logic and exponential backoff"""
        for attempt in range(1, self.max_retries + 1):
            try:
                resp = requests.get(url, headers=self.headers, timeout=self.timeout)
                if resp.status_code == 200:
                    return resp.text
                else:
                    print(f"Warning: status {resp.status_code} for {url}")
            except requests.RequestException as e:
                print(f"Attempt {attempt} failed for {url}: {e}")

            if attempt < self.max_retries:
                sleep(2**attempt)  # 2, 4, 8 seconds

        print(f"Failed to fetch {url} after {self.max_retries} attempts")
        return None

    def scrape(self):
        for letter in self.letters:
            page = 1
            page_failures = 0

            while True:
                url = f"{self.base_url}?pageNumber={page}&currentFilter={letter}"
                html = self.fetch_with_retries(url)

                if not html:
                    page_failures += 1

                    if page_failures >= self.max_retries:
                        print(
                            f"Page {page} failed repeatedly. Skipping to next letter."
                        )
                        break

                    print(f"Page {page} failed. Retrying...")
                    sleep(1)
                    continue

                page_failures = 0

                rows = self.parser.parse_list_page(html)
                if not rows:
                    break

                for row in rows:
                    view_link = row.get("view_link")

                    if view_link:
                        view_url = urljoin(self.view_base_url, view_link)
                        view_html = self.fetch_with_retries(view_url)

                        if view_html:
                            details = self.parser.parse_view_page(view_html)
                            row.update(details)

                    self.serializer.write_row(row)

                print(f"Letter {letter} page {page} done")
                page += 1
                sleep(0.5)
