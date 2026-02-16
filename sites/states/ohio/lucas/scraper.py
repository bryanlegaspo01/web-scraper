import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin


class LucasScraper:
    def __init__(self, config, logger):
        self.config = config
        self.logger = logger

    def get_latest_pdf_url(self):
        newsflash_url = self.config['site']['newsflash_url']
        base_url = self.config['site']['base_url']

        self.logger.info(f"Fetching Newsflash page: {newsflash_url}")

        headers = {
            "User-Agent": "Mozilla/5.0"
        }

        resp = requests.get(newsflash_url, headers=headers, timeout=30)
        resp.raise_for_status()

        soup = BeautifulSoup(resp.text, "html.parser")

        # Find first link pointing to DocumentCenter/View
        link = soup.find("a", href=lambda href: href and "DocumentCenter/View" in href)

        if not link:
            raise RuntimeError("Could not find PDF link on Newsflash page")

        pdf_url = urljoin(base_url, link["href"])

        self.logger.info(f"Found PDF URL: {pdf_url}")

        return pdf_url
