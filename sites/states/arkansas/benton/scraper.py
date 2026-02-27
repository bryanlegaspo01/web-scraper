import time
import logging
import sys
import os
import glob
import pandas as pd
import yaml
from selenium import webdriver
from selenium.webdriver.common.by import By


class BentonScraper:
    def __init__(self, config_path="sites/states/arkansas/benton/config.yaml"):
        with open(config_path, "r") as f:
            self.config = yaml.safe_load(f)

        self.logger = logging.getLogger("BentonScraper")
        self.logger.setLevel(logging.INFO)
        if not self.logger.handlers:
            handler = logging.StreamHandler(sys.stdout)
            formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)

        self.data = []
        self.download_dir = os.path.abspath("data/raw")
        os.makedirs(self.download_dir, exist_ok=True)

        self._setup_driver()

    def _setup_driver(self):
        options = webdriver.ChromeOptions()
        prefs = {
            "download.default_directory": self.download_dir,
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "safebrowsing.enabled": True,
        }
        options.add_experimental_option("prefs", prefs)

        if self.config["scraper"]["headless"]:
            options.add_argument("--headless")
        options.add_argument(f"user-agent={self.config['scraper']['user_agent']}")

        self.driver = webdriver.Chrome(options=options)

    def scrape_cosl(self):
        """Step 1: Download and Parse the State Excel File"""
        self.logger.info("Step 1: Loading COSL Website...")
        self.driver.get(self.config["scraper"]["base_url_cosl"])
        time.sleep(3)

        try:
            # Try to click download link
            try:
                link = self.driver.find_element(
                    By.PARTIAL_LINK_TEXT, "Available Excess Proceeds"
                )
                self.logger.info("Found download link. Clicking...")
                link.click()
            except Exception:
                self.logger.warning(
                    "Link not found? Checking if file already exists..."
                )

            if self._wait_for_download():
                self._process_downloaded_file()

        except Exception as e:
            self.logger.error(f"Failed to initiate download or process file: {e}")

    def _wait_for_download(self, timeout=60):
        self.logger.info(f"Waiting up to {timeout}s for download...")
        end_time = time.time() + timeout

        while time.time() < end_time:
            files = glob.glob(os.path.join(self.download_dir, "*.xlsx"))
            temp_files = glob.glob(os.path.join(self.download_dir, "*.crdownload"))

            if files and not temp_files:
                return True
            time.sleep(1)

        self.logger.warning("Download timed out.")
        return False

    def _process_downloaded_file(self):
        """Reads the Excel file with Date Debugging"""
        try:
            files = glob.glob(os.path.join(self.download_dir, "*.xlsx"))
            latest_file = max(files, key=os.path.getctime)
            self.logger.info(f"Processing file: {latest_file}")

            df = pd.read_excel(latest_file)
            df.columns = df.columns.str.strip().str.upper()

            # Identify Key Columns
            county_col = next((c for c in df.columns if "COUNTY" in c), None)
            amount_col = next(
                (c for c in df.columns if "AMOUNT" in c or "EXCESS" in c), None
            )
            parcel_col = next((c for c in df.columns if "PARCEL" in c), None)
            owner_col = next((c for c in df.columns if "OWNER" in c), None)
            date_col = next(
                (c for c in df.columns if "DEEDDATE" in c or "DATE" in c), None
            )

            # Filter by County
            target_county = self.config["scraper"]["county"].upper()
            mask = (
                df[county_col]
                .astype(str)
                .str.upper()
                .str.strip()
                .str.contains(target_county, na=False)
            )
            benton_data = df[mask].copy()
            self.logger.info(
                f"Found {len(benton_data)} rows for county '{target_county}'."
            )

            # --- DATE FILTERING LOGIC ---
            target_year = self.config["scraper"].get("target_year")

            if date_col and not benton_data.empty:
                # Convert to datetime
                benton_data[date_col] = pd.to_datetime(
                    benton_data[date_col], errors="coerce"
                )

                # PRINT DEBUG INFO
                unique_years = benton_data[date_col].dt.year.dropna().unique()
                self.logger.info(f"📅 YEARS FOUND IN FILE: {sorted(unique_years)}")

                if target_year:
                    # Filter specifically for the target year
                    filtered_data = benton_data[
                        benton_data[date_col].dt.year == target_year
                    ]

                    if len(filtered_data) == 0:
                        self.logger.warning(f"⚠️ NO RECORDS FOUND FOR {target_year}!")
                        self.logger.warning("Returning ALL years so you get data.")
                        # Fallback: Don't filter if result is 0
                    else:
                        benton_data = filtered_data
                        self.logger.info(
                            f"✅ Filtered to {len(benton_data)} rows from {target_year}."
                        )

            # Filter by Amount
            min_amount = self.config["scraper"]["min_surplus_amount"]
            if amount_col:
                benton_data[amount_col] = (
                    benton_data[amount_col]
                    .astype(str)
                    .replace(r"[\$,]", "", regex=True)
                    .astype(float)
                )
                high_value = benton_data[benton_data[amount_col] >= min_amount]
            else:
                high_value = benton_data

            self.logger.info(f"Final Count: {len(high_value)} high-value leads.")

            for _, row in high_value.iterrows():
                record = {
                    "parcel_id": row.get(parcel_col, "N/A"),
                    "former_owner": row.get(owner_col, "N/A"),
                    "excess_amount": row.get(amount_col, 0.0),
                    "sale_date": str(row.get(date_col, "N/A")),
                }
                self.data.append(record)

        except Exception as e:
            self.logger.error(f"Error processing Excel file: {e}")

    def close(self):
        self.driver.quit()
