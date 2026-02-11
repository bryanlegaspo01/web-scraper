"""Franklin County Unclaimed Sales Proceeds scraper implementation"""
import logging
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

from core.base.scraper import BaseScraper
from .selectors import Selectors


class FranklinScraper(BaseScraper):
    """Scraper for Franklin County Unclaimed Sales Proceeds site"""

    def __init__(self, config, driver):
        """Initialize the scraper"""
        super().__init__(config, driver)
        self.logger = logging.getLogger(__name__)
        self.timeout = config.get('scraping', {}).get('wait_timeout', 15)

    def scrape(self):
        """
        Scrape Franklin County Unclaimed Sales Proceeds data
        
        Returns:
            str: Raw HTML page source containing the data table
        """
        try:
            # Navigate to the target URL
            url = self.config['site']['url']
            self.logger.info(f"Navigating to: {url}")
            self.driver.get(url)
            
            # Wait for the data table to load
            self.logger.info("Waiting for data table to load...")
            self._wait_for_table()
            
            self.logger.info("Table loaded successfully")
            
            # Get the page source
            page_source = self.driver.page_source
            
            self.logger.info("Page source retrieved successfully")
            return page_source
            
        except TimeoutException:
            self.logger.error("Timeout waiting for table to load")
            raise
        except Exception as e:
            self.logger.error(f"Error during scraping: {str(e)}")
            raise

    def _wait_for_table(self):
        """Wait for the data table to be present on the page"""
        try:
            WebDriverWait(self.driver, self.timeout).until(
                EC.presence_of_element_located((By.TAG_NAME, Selectors.TABLE))
            )
        except TimeoutException:
            self.logger.error(f"Table not found after {self.timeout} seconds")
            raise

    def _scroll_to_bottom(self):
        """Scroll to the bottom of the page (if pagination is needed)"""
        self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        self.logger.info("Scrolled to bottom of page")