"""Carroll County scraper implementation"""
import time
from core.base.scraper import BaseScraper
from .selectors import Selectors

class CarrollScraper(BaseScraper):
    """Scraper for Carroll County surplus site"""

    def scrape(self):
        """Scrape Carroll County surplus data"""
        self.driver.get(self.config['site']['url'])
        
        # Add a delay to ensure the page is fully loaded
        time.sleep(5)
        
        return self.driver.page_source
