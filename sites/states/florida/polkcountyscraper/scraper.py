"""Polk County surplus funds scraper"""
from core.base.scraper import BaseScraper
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from selenium.common.exceptions import TimeoutException
from .css_selectors import Selectors

class Scraper(BaseScraper):
    """Scraper for Polk County surplus funds list"""
    
    def scrape(self):
        """Navigate to page and return HTML content"""
        # Navigate to the surplus funds page
        self.driver.get(self.config['site']['url'])
        
        # Wait for the data table to load
        try:
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, Selectors.DATA_TABLE))
            )
        except TimeoutException as e:
            print(f"Warning: Table not found with default selector: {e}")
        
        # Return the page HTML for parsing
        return self.driver.page_source
