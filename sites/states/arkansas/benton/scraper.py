import time
import logging
import sys
import os
import glob
import tempfile
import shutil
import urllib.request
import urllib.error
import urllib.parse
import pandas as pd
import yaml
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    NoSuchElementException,
    ElementClickInterceptedException,
    WebDriverException,
    TimeoutException,
)

class BentonScraper:
    def __init__(self, config_path="sites/states/arkansas/benton/config.yaml"):
        with open(config_path, "r") as f:
            self.config = yaml.safe_load(f)
        
        self.logger = logging.getLogger("BentonScraper")
        self.logger.setLevel(logging.INFO)
        if not self.logger.handlers:
            handler = logging.StreamHandler(sys.stdout)
            formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)

        self.data = []
        self.download_dir = os.path.abspath("data/raw")
        os.makedirs(self.download_dir, exist_ok=True)
        
        self._setup_driver()

    def _setup_driver(self):
        """Attaches to an already open Chrome window on port 9222"""
        options = webdriver.ChromeOptions()
        options.add_experimental_option("debuggerAddress", "127.0.0.1:9222")

        try:
            self.logger.info("🔗 Attaching to existing Chrome window on port 9222...")
            self.driver = webdriver.Chrome(options=options)
        except Exception as e:
            self.logger.error("❌ Could not attach to Chrome. Check port 9222.", exc_info=True)
            raise

    def scrape_cosl(self):
        """Step 1: Download and Parse the State Excel File"""
        self.logger.info("Step 1: Loading COSL Website...")
        self.driver.get(self.config['scraper']['base_url_cosl'])
        time.sleep(3)

        try:
            link = self.driver.find_element(By.PARTIAL_LINK_TEXT, "Available Excess Proceeds")
            href = link.get_attribute("href")
            self.logger.info(f"Found link. Downloading directly via Python: {href}")
            
            dest_path = os.path.join(self.download_dir, "excessproceeds.xlsx")
            parsed = urllib.parse.urlparse(href)
            if parsed.scheme not in ("http", "https"):
                raise ValueError(f"Invalid URL scheme: {parsed.scheme!r}")
            try:
                with urllib.request.urlopen(href, timeout=30) as response:
                    tmp_fd, tmp_path = tempfile.mkstemp(dir=self.download_dir)
                    try:
                        with os.fdopen(tmp_fd, 'wb') as tmp_file:
                            shutil.copyfileobj(response, tmp_file)
                        shutil.move(tmp_path, dest_path)
                    except Exception:
                        try:
                            os.unlink(tmp_path)
                        except OSError:
                            pass
                        raise
            except (urllib.error.URLError, urllib.error.HTTPError, OSError, ValueError) as dl_err:
                self.logger.error(f"Download failed: {dl_err}")
                return
            self.logger.info("✅ Download complete!")
            
            self._process_downloaded_file()
            
        except Exception as e:
            self.logger.error(f"Failed to initiate download or process file: {e}")

    def _process_downloaded_file(self):
        """Reads the Excel file and filters for Benton leads with year fallback"""
        try:
            files = glob.glob(os.path.join(self.download_dir, "*.xls*"))
            if not files:
                self.logger.error("No Excel files found!")
                return
                
            latest_file = max(files, key=os.path.getctime)
            self.logger.info(f"Processing file: {latest_file}")
            
            df = pd.read_excel(latest_file)
            df.columns = df.columns.str.strip().str.upper()
            
            # Identify Column Names
            county_col = next((c for c in df.columns if 'COUNTY' in c), None)
            amount_col = next((c for c in df.columns if 'AMOUNT' in c or 'EXCESS' in c), None)
            parcel_col = next((c for c in df.columns if 'PARCEL' in c), None)
            owner_col = next((c for c in df.columns if 'OWNER' in c), None)
            date_col = next((c for c in df.columns if 'DEEDDATE' in c or 'DATE' in c), None)

            # Filter by County
            target_county = self.config['scraper']['county'].upper()
            mask = df[county_col].astype(str).str.upper().str.strip().str.contains(target_county, na=False)
            benton_data = df[mask].copy()

            # Optional Year Filtering with Fallback
            target_year = self.config['scraper'].get('target_year')
            if date_col and not benton_data.empty:
                benton_data[date_col] = pd.to_datetime(benton_data[date_col], errors='coerce')
                if target_year:
                    filtered_by_year = benton_data[benton_data[date_col].dt.year == target_year]
                    if not filtered_by_year.empty:
                        benton_data = filtered_by_year
                        self.logger.info(f"Filtered for year: {target_year}")
                    else:
                        self.logger.warning(f"No records found for {target_year}, keeping all years to avoid 0 results.")

            # Filter by Amount
            min_amount = self.config['scraper']['min_surplus_amount']
            if amount_col:
                benton_data[amount_col] = benton_data[amount_col].astype(str).replace(r'[\$,]', '', regex=True).astype(float)
                high_value = benton_data[benton_data[amount_col] >= min_amount]
            else:
                high_value = benton_data

            self.logger.info(f"Final Count: {len(high_value)} high-value leads.")

            for _, row in high_value.iterrows():
                self.data.append({
                    "parcel_id": row.get(parcel_col, "N/A"),
                    "former_owner": row.get(owner_col, "N/A"),
                    "excess_amount": row.get(amount_col, 0.0),
                    "sale_date": str(row.get(date_col, "N/A")),
                    "property_address": "N/A",
                    "mailing_address": "N/A",
                    "sale_amount": None
                })
        except Exception as e:
            self.logger.error(f"Error processing Excel: {e}")

    def enrich_with_county_data(self) -> int:
        """Step 2: Scrape Detailed Info from ARCountyData Detail Pages.

        Returns:
            int: number of records successfully enriched with at least one field.
        """
        self.logger.info("Step 2: Enriching leads with ARCountyData...")
        enriched_count = 0
        base_url = "https://www.arcountydata.com/county.asp"
        self.driver.get(base_url)
        self.logger.info("🚨 ACTION REQUIRED: Click 'Search Real Estate Records' in browser NOW.")
        try:
            WebDriverWait(self.driver, 120).until(EC.url_changes(base_url))
            self.logger.info("✅ Navigation detected, proceeding.")
        except TimeoutException:
            self.logger.error("❌ Timed out (120s) waiting for user navigation. Proceeding with current page.")

        # Lock in the search page URL dynamically
        search_page_url = self.driver.current_url

        for record in self.data:
            parcel_id = record['parcel_id']
            if parcel_id == "N/A": continue

            try:
                self.logger.info(f"Searching: {parcel_id}")
                self.driver.get(search_page_url)
                time.sleep(2)
                
                # 1. Type Parcel and Search
                try:
                    search_input = self.driver.find_element(By.XPATH, "//input[contains(@name, 'Parcel')]")
                    search_input.clear()
                    search_input.send_keys(parcel_id)
                    self.driver.find_element(By.XPATH, "//input[@type='submit' or @value='Search']").click()
                    time.sleep(3)
                except (NoSuchElementException, WebDriverException) as e:
                    self.logger.warning(f"Search form failed for {parcel_id}: {e}")
                    continue
                except (SystemExit, KeyboardInterrupt):
                    raise

                # 2. If we land on a RESULTS page, click the first parcel link
                if "results" in self.driver.current_url.lower():
                    try:
                        parcel_link = self.driver.find_element(By.PARTIAL_LINK_TEXT, parcel_id)
                        parcel_link.click()
                        time.sleep(3)
                    except (NoSuchElementException, ElementClickInterceptedException, WebDriverException) as e:
                        self.logger.warning(f"Could not click result link for {parcel_id}: {e}")
                        continue

                # 3. DETAILS Page Scraping
                try:
                    record['property_address'] = self.driver.find_element(By.XPATH, "//td[contains(.,'Property Address')]/following-sibling::td").text.strip()
                except Exception as e:
                    self.logger.debug(f"failed to extract property_address: {e}")

                try:
                    record['mailing_address'] = self.driver.find_element(By.XPATH, "//td[contains(.,'Mailing Address')]/following-sibling::td").text.strip()
                except Exception as e:
                    self.logger.debug(f"failed to extract mailing_address: {e}")

                try:
                    raw_sale = self.driver.find_element(By.XPATH, "//td[contains(.,'Sale Price')]/following-sibling::td").text.strip()
                    record['sale_amount'] = float(raw_sale.replace('$', '').replace(',', '')) if raw_sale else None
                except Exception as e:
                    self.logger.debug(f"failed to extract sale_amount: {e}")

                # Count record as enriched if any detail field was populated
                if any(record.get(f) not in (None, "N/A", "") for f in ("property_address", "mailing_address", "sale_amount")):
                    enriched_count += 1

            except Exception as e:
                self.logger.error(f"Failed enrichment for {parcel_id}: {e}")

        self.logger.info(f"Enrichment complete: {enriched_count}/{len(self.data)} records enriched.")
        return enriched_count

    def close(self):
        self.logger.info("Scraping session ended. Reviewing data...")