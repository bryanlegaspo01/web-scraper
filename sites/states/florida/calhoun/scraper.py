from core.base.scraper import BaseScraper
from core.browser import create_driver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from .selectors import POPUP_BUTTON
import logging

class CalhounScraper(BaseScraper):
    def scrape(self):
        driver = create_driver(self.config.get("selenium", {}))
        url = self.config["url"]

        logging.info(f"Loading {url}")
        driver.get(url)

        try:
            WebDriverWait(driver, self.config["selenium"]["page_timeout"]).until(
                lambda d: d.execute_script("return document.readyState") == "complete"
            )
        except TimeoutException:
            logging.warning("Page load timeout")

        # Optional popup
        try:
            WebDriverWait(driver, self.config["selenium"]["popup_timeout"]).until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, POPUP_BUTTON))
            ).click()
            logging.info("Popup accepted")
        except TimeoutException:
            logging.info("No popup found")

        html = driver.page_source
        driver.quit()
        return html
