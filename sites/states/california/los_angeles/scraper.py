"""Los Angeles County scraper implementation"""

from core.base.scraper import BaseScraper


class LosAngelesScraper(BaseScraper):
    """Scraper for Los Angeles County surplus site"""

    def scrape(self):
        """Scrape LA County surplus data"""
        self.driver.get(self.config["site"]["url"])
        # Implementation here
        return []
