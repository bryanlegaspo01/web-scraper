from core.base.scraper import BaseScraper

class Scraper(BaseScraper):
    def scrape(self):
        self.driver.get(self.config['site']['url'])
        return []
