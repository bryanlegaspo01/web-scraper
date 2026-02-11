import requests
from .parser import BaxterParser
from .serializer import BaxterSerializer
import yaml
from time import sleep

class BaxterScraper:
    def __init__(self, config_file):
        with open(config_file) as f:
            self.config = yaml.safe_load(f)

        self.base_url = self.config["base_url"]
        self.view_base_url = self.config["view_base_url"]
        self.county_filter = self.config["county_filter"]
        self.letters = self.config["letters"]
        self.headers = self.config.get("headers", {})
        self.timeout = self.config.get("timeout", 30)  # updated timeout
        self.max_retries = self.config.get("max_retries", 3)

        self.parser = BaxterParser()
        self.serializer = BaxterSerializer(self.config["output_file"])

    def fetch_with_retries(self, url):
        """Fetch URL with retry logic"""
        for attempt in range(1, self.max_retries + 1):
            try:
                resp = requests.get(url, headers=self.headers, timeout=self.timeout)
                if resp.status_code == 200:
                    return resp.text
                else:
                    print(f"Warning: status {resp.status_code} for {url}")
            except requests.RequestException as e:
                print(f"Attempt {attempt} failed for {url}: {e}")
        print(f"Failed to fetch {url} after {self.max_retries} attempts")
        return None

    def scrape(self):
        for letter in self.letters:
            page = 1
            while True:
                url = f"{self.base_url}?pageNumber={page}&currentFilter={letter}"
                html = self.fetch_with_retries(url)
                if not html:
                    print(f"Page {page} failed after {self.max_retries} retries, retrying after 1 sec...")
                    sleep(1)
                    continue  # retry the same page

                rows = self.parser.parse_list_page(html)
                if not rows:
                    break

                for row in rows:
                    if row["county"] != self.county_filter:
                        continue

                    # Fetch view page with retries
                    view_html = self.fetch_with_retries(self.view_base_url + row["view_link"])
                    if view_html:
                        details = self.parser.parse_view_page(view_html)
                        row.update(details)

                    # Write row immediately
                    self.serializer.write_row(row)

                print(f"Letter {letter} page {page} done")
                page += 1
                sleep(0.5)  # tiny delay to prevent timeouts
