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
        
        # Wait for the data table to load using more robust selectors
        try:
            # Try to wait for any table that's likely the data table
            # Using a generic table wait since specific selectors may vary
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "table"))
            )
            print("Info: Table element loaded on page")
        except Exception as e:
            print(f"Warning: Table not found: {e}")
        
        # Return the page HTML for parsing
        return self.driver.page_source
