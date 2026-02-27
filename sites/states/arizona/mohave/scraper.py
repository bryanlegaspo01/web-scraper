"""Mohave County scraper implementation"""

from core.base.scraper import BaseScraper
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from .selectors import Selectors


class MohaveScraper(BaseScraper):
    """Scraper for Mohave County excess proceeds site"""

    def scrape(self):
        """Scrape Mohave County table data"""
        # Load the page
        self.driver.get(self.config["site"]["url"])

        # Wait for table to load
        wait_timeout = self.config["scraping"]["wait_timeout"]
        WebDriverWait(self.driver, wait_timeout).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, Selectors.TABLE))
        )

        # Find all table rows
        rows = self.driver.find_elements(By.CSS_SELECTOR, Selectors.TABLE_ROWS)

        # Extract data from each row
        items = []
        for row in rows:
            try:
                # Extract each column
                case_number = row.find_element(
                    By.CSS_SELECTOR, Selectors.CASE_NUMBER
                ).text.strip()
                trustor = row.find_element(
                    By.CSS_SELECTOR, Selectors.TRUSTOR
                ).text.strip()
                deposit_date = row.find_element(
                    By.CSS_SELECTOR, Selectors.DEPOSIT_DATE
                ).text.strip()
                deposit_amount = row.find_element(
                    By.CSS_SELECTOR, Selectors.DEPOSIT_AMOUNT
                ).text.strip()
                current_balance = row.find_element(
                    By.CSS_SELECTOR, Selectors.CURRENT_BALANCE
                ).text.strip()

                # Create item dict
                item = {
                    "case_number": case_number,
                    "trustor": trustor,
                    "deposit_date": deposit_date,
                    "deposit_amount": deposit_amount,
                    "current_balance": current_balance,
                }

                items.append(item)

            except Exception as e:
                # Log error but continue with other rows
                print(f"Error parsing row: {e}")
                continue

        return items
