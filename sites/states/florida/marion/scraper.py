from pathlib import Path
import pdfplumber
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from datetime import datetime
import csv
import pandas as pd

from .parser import MarionPDFParser  # OOP parser

class Scraper:
    """Scraper for Marion County Surplus PDF + Parcel Info"""

    def __init__(self, config: dict):
        self.config = config
        self.data_dir = Path(config.get("data_dir", "data/raw"))
        self.pdf_file = self.data_dir / "marion_tax_deed_surplus.pdf"
        self.pdf_url = config["pdf_url"]
        self.enriched_dir = Path(config.get("enriched_dir", "data/enriched"))

        # Create directories if they don't exist
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.enriched_dir.mkdir(parents=True, exist_ok=True)

    # ----------------------
    # Utilities
    # ----------------------
    def download_file(self, url: str, path: Path):
        import requests
        if not path.exists():
            print(f"Downloading PDF to: {path.resolve()}")
            resp = requests.get(url)
            path.write_bytes(resp.content)
            print("Download complete.")
        else:
            print(f"PDF already exists at: {path.resolve()}")

    @staticmethod
    def utc_now_iso() -> str:
        return datetime.utcnow().isoformat()

    @staticmethod
    def valid_parcel_number(parcel: str) -> bool:
        """Allow parcel numbers with digits and dashes, minimum 8 digits."""
        if not parcel:
            return False
        clean = parcel.replace("-", "").replace(" ", "")
        return clean.isdigit() and len(clean) >= 8

    # ----------------------
    # PDF Scraping
    # ----------------------
    def scrape_pdf(self) -> list[dict]:
        self.download_file(self.pdf_url, self.pdf_file)
        records = []
        parser = MarionPDFParser()

        with pdfplumber.open(self.pdf_file) as pdf:
            for page_num, page in enumerate(pdf.pages, start=1):
                text = page.extract_text()
                if not text:
                    print(f"Page {page_num} has no text, skipping.")
                    continue
                page_records = parser.parse(text)
                for rec in page_records:
                    rec.update({
                        "County": "Marion",
                        "State": "FL",
                        "Source PDF": self.pdf_url,
                        "scraped_at": self.utc_now_iso()
                    })
                    records.append(rec)

        print(f"Total records parsed from PDF: {len(records)}")
        return records

    # ----------------------
    # Parcel Scraping
    # ----------------------
    def scrape_parcel(self, driver, parcel_number: str) -> dict:
        if not self.valid_parcel_number(parcel_number):
            print(f"Skipping invalid parcel number: {parcel_number}")
            return {}
        try:
            url = f"https://www.pa.marion.fl.us/PropertySearch.aspx?SearchBy=ParcelR&Parms={parcel_number}"
            driver.get(url)
            wait = WebDriverWait(driver, self.config.get("timeout", 10))
            table = wait.until(EC.presence_of_element_located((By.CLASS_NAME, "mctable")))
            rows = table.find_elements(By.TAG_NAME, "tr")
            if len(rows) < 2:
                print(f"No data found for parcel {parcel_number}")
                return {}
            cells = rows[1].find_elements(By.TAG_NAME, "td")
            owner_name = cells[4].text.strip()
            return {"Parcel Number": parcel_number, "Owner Name": owner_name}
        except Exception as e:
            print(f"Error scraping parcel {parcel_number}: {e}")
            return {}

    # ----------------------
    # CSV Saving
    # ----------------------
    def save_csv(self, records: list[dict], path: Path):
        if not records:
            print("No records to save.")
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=records[0].keys())
            writer.writeheader()
            writer.writerows(records)
        print(f"CSV saved to: {path.resolve()}")

    # ----------------------
    # Full Scrape
    # ----------------------
    def scrape(self) -> list[dict]:
        # Step 1: parse PDF
        records = self.scrape_pdf()
        if not records:
            print("No records found in PDF.")
            return []

        enriched_file = self.enriched_dir / "marion_property_search.csv"

        # Step 2: load existing progress
        enriched_records = []
        done_parcels = set()
        if enriched_file.exists():
            df = pd.read_csv(enriched_file)
            done_parcels = set(df["Parcel Number"].astype(str))
            enriched_records = df.to_dict("records")
            print(f"Resuming {len(done_parcels)} parcels already scraped.")

        # Step 3: open Chrome once
        options = Options()
        if self.config.get("headless", True):
            options.add_argument("--headless")
        options.add_argument("--disable-gpu")
        options.add_argument(f"--window-size={self.config.get('window_size','1920,1080')}")
        driver = webdriver.Chrome(options=options)

        total = len(records)
        try:
            for idx, rec in enumerate(records, start=1):
                parcel_number = str(rec.get("Parcel Number")).strip()

                # Skip if already scraped
                if not parcel_number or parcel_number in done_parcels:
                    continue

                print(f"[{idx}/{total}] Scraping parcel {parcel_number}...")
                result = self.scrape_parcel(driver, parcel_number)

                if result:
                    merged = {**rec, **result}
                    enriched_records.append(merged)
                    done_parcels.add(parcel_number)

                    # Save progress after each successful parcel
                    self.save_csv(enriched_records, enriched_file)

        finally:
            driver.quit()

        print(f"Finished scraping. Total saved: {len(enriched_records)}")
        return enriched_records
