# ruff: noqa
from core.base.scraper import BaseScraper
from core.exceptions import ScraperException
from core.logger import get_logger
import time
import os
import requests
from .css_selectors import Selectors
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By


logger = get_logger(__name__)


class Scraper(BaseScraper):
    def scrape(self):
        """
        Navigate to Yuma County excess proceeds page, extract 3 CSV download links,
        click them to download, read the CSV files, return dict with CSV strings.

        Returns:
            dict: {'affidavit_csv': '...', 'state_deeded_csv': '...', 'trustee_sale_csv': '...'}
        """
        try:
            # Navigate to the page
            url = self.config["site"]["url"]
            logger.info(f"Navigating to {url}")
            self.driver.get(url)

            # Wait for page to load
            wait_timeout = self.config["scraping"].get("wait_timeout", 20)
            waiter = WebDriverWait(self.driver, wait_timeout)

            logger.info(f"Page loaded. Title: {self.driver.title}")
            logger.info(f"Current URL: {self.driver.current_url}")
            logger.info(f"Page source length: {len(self.driver.page_source)}")

            # Wait for the page to have body content and JS to execute
            waiter.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
            time.sleep(2)  # Extra wait for JavaScript rendering

            # Extract the 3 CSV download links from the selectors
            logger.info(f"Looking for affidavit link")
            try:
                affidavit_elem = waiter.until(
                    EC.presence_of_element_located((By.XPATH, Selectors.AFFIDAVIT_LINK))
                )
                logger.info(f"✓ Found affidavit link!")
            except Exception as e:
                logger.error(f"Failed to find affidavit element")
                logger.error(f"  Page title: {self.driver.title}")
                logger.error(f"  Current URL: {self.driver.current_url}")
                logger.error(f"  Page source length: {len(self.driver.page_source)}")

                # Save page source for inspection
                with open("page_source_debug.html", "w", encoding="utf-8") as f:
                    f.write(self.driver.page_source)
                logger.error(f"  Page source saved to page_source_debug.html")
                logger.error(f"  First 1500 chars:\n{self.driver.page_source[:1500]}")

                # Search for all links on page
                logger.error(f"  Searching for any links...")
                all_links = self.driver.find_elements(By.TAG_NAME, "a")
                logger.error(f"  Found {len(all_links)} total links")
                for i, link in enumerate(all_links[:30]):
                    text = link.text.strip()
                    href = link.get_attribute("href")
                    logger.error(f"    Link {i}: '{text[:60]}' -> {href}")

                raise

            logger.info(f"Looking for state deeded link")
            try:
                state_deeded_elem = waiter.until(
                    EC.presence_of_element_located(
                        (By.XPATH, Selectors.STATE_DEEDED_LINK)
                    )
                )
                logger.info(f"✓ Found state deeded link!")
            except Exception as e:
                logger.error(f"Failed to find state deeded element: {e}")
                raise

            logger.info(f"Looking for trustee sale link")
            try:
                trustee_sale_elem = waiter.until(
                    EC.presence_of_element_located(
                        (By.XPATH, Selectors.TRUSTEE_SALE_LINK)
                    )
                )
                logger.info(f"✓ Found trustee sale link!")
            except Exception as e:
                logger.error(f"Failed to find trustee sale element: {e}")
                raise

            # Get download URLs from the elements
            affidavit_url = affidavit_elem.get_attribute("href")
            state_deeded_url = state_deeded_elem.get_attribute("href")
            trustee_sale_url = trustee_sale_elem.get_attribute("href")

            logger.info(f"✓ Extracted URLs:")
            logger.info(f"  Affidavit: {affidavit_url}")
            logger.info(f"  State Deeded: {state_deeded_url}")
            logger.info(f"  Trustee Sale: {trustee_sale_url}")

            # Build absolute URLs if needed (handle relative URLs)
            base_url = self.config["site"]["url"].rsplit("/", 1)[0]
            affidavit_url = self._make_absolute_url(affidavit_url, base_url)
            state_deeded_url = self._make_absolute_url(state_deeded_url, base_url)
            trustee_sale_url = self._make_absolute_url(trustee_sale_url, base_url)

            logger.info(f"Absolute URLs:")
            logger.info(f"  Affidavit: {affidavit_url}")
            logger.info(f"  State Deeded: {state_deeded_url}")
            logger.info(f"  Trustee Sale: {trustee_sale_url}")

            # Download CSVs via HTTP requests with Selenium cookies
            logger.info(f"Downloading CSV files via HTTP...")
            cookies = {c["name"]: c["value"] for c in self.driver.get_cookies()}

            logger.info(f"  Downloading affidavit CSV...")
            affidavit_csv = self._download_csv_http(affidavit_url, cookies)
            logger.info(f"  ✓ Affidavit CSV: {len(affidavit_csv)} chars")

            logger.info(f"  Downloading state deeded CSV...")
            state_deeded_csv = self._download_csv_http(state_deeded_url, cookies)
            logger.info(f"  ✓ State deeded CSV: {len(state_deeded_csv)} chars")

            logger.info(f"  Downloading trustee sale CSV...")
            trustee_sale_csv = self._download_csv_http(trustee_sale_url, cookies)
            logger.info(f"  ✓ Trustee sale CSV: {len(trustee_sale_csv)} chars")

            return {
                "affidavit_csv": affidavit_csv,
                "state_deeded_csv": state_deeded_csv,
                "trustee_sale_csv": trustee_sale_csv,
            }
        except Exception as e:
            logger.error(f"Scraping failed: {e}")
            raise ScraperException(f"Failed to scrape Yuma data: {str(e)}")
