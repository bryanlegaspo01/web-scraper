import requests
from io import BytesIO
from .parser import SumterParser
from core.logger import get_logger
from bs4 import BeautifulSoup
import urllib.parse
from pathlib import Path
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
from datetime import datetime
import re
import os
import json
import csv

logger = get_logger("sumter_scraper", log_file="logs/sumter_scraper.log")


class SumterScraper:
    def __init__(self, config):
        self.config = config
        self.parser = SumterParser()
        logger.info("Scraper initialized")

    def get_latest_pdf_url(self):
        page_url = self.config["request"]["url"]
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

        r = requests.get(
            page_url, headers=headers, timeout=self.config["request"].get("timeout", 60)
        )
        r.raise_for_status()

        soup = BeautifulSoup(r.text, "html.parser")
        link_tag = soup.find("a", string="Downloadable PDF")
        if not link_tag:
            logger.error("Could not find PDF link on page")
            raise ValueError("PDF link not found")

        pdf_url = link_tag["href"]
        # If Google Docs viewer URL, extract the export link
        if "docs.google.com/viewer" in pdf_url:
            parsed = urllib.parse.urlparse(pdf_url)
            query = urllib.parse.parse_qs(parsed.query)
            pdf_url = query["url"][0]  # actual export URL

        logger.info(f"Latest PDF URL found: {pdf_url}")
        return pdf_url

    def download_pdf(self):
        pdf_url = self.get_latest_pdf_url()
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
        timeout = self.config["request"].get("timeout", 60)

        logger.info(f"Starting PDF download from {pdf_url}")
        try:
            r = requests.get(pdf_url, headers=headers, timeout=timeout)
            r.raise_for_status()
            logger.info("PDF downloaded successfully")
            return BytesIO(r.content)
        except requests.RequestException:
            logger.exception("Failed to download PDF")
            raise

    def load_progress(self):
        filename = self.config["output"]["json_path"]
        if os.path.exists(filename):
            with open(filename, "r", encoding="utf-8") as f:
                return json.load(f)
        return []

    def save_progress(self, data):
        filename = self.config["output"]["json_path"]
        Path(filename).parent.mkdir(parents=True, exist_ok=True)
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def save_csv(self, data):
        if not data:
            return

        filename = self.config["output"]["csv_path"]
        Path(filename).parent.mkdir(parents=True, exist_ok=True)

        # Dynamically include all keys present in any record
        keys = []
        for row in data:
            for k in row.keys():
                if k not in keys:
                    keys.append(k)

        with open(filename, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=keys)
            writer.writeheader()
            writer.writerows(data)

    def run(self):
        logger.info("Scraper run started")

        pdf_file = self.download_pdf()
        fresh_data = self.parser.parse(pdf_file, self.config["request"]["url"])

        # Load existing progress
        saved_data = self.load_progress()
        processed_parcels = {item["parcel_number"] for item in saved_data}

        # Only process parcels not yet done
        remaining = [
            r for r in fresh_data if r["parcel_number"] not in processed_parcels
        ]

        logger.info(f"{len(remaining)} parcels remaining to process")

        # Enrich only remaining
        enriched = self.enrich_with_sales(remaining)

        # Merge old + new
        final_data = saved_data + enriched

        # Save after batch
        self.save_progress(final_data)
        self.save_csv(final_data)

        logger.info(f"Finished. Total saved: {len(final_data)}")
        return final_data

    def enrich_with_sales(self, records):
        saved_data = self.load_progress()
        processed_parcels = {item["parcel_number"] for item in saved_data}

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=False)
            context = browser.new_context()
            page = context.new_page()

            for record in records:
                parcel = record.get("parcel_number")

                # Status: no_parcel if empty
                if not parcel or str(parcel).strip() == "":
                    record.update(
                        {"sale_price": None, "amount_owed": None, "status": "no_parcel"}
                    )
                    saved_data.append(record)
                    logger.info("Parcel missing: set status no_parcel")
                    self.save_progress(saved_data)
                    self.save_csv(saved_data)
                    continue

                if parcel in processed_parcels:
                    logger.info(f"Skipping already processed parcel {parcel}")
                    continue

                sale_date_pdf = record.get("sale_date")
                surplus_raw = record.get("amount_of_surplus", 0) or 0
                try:
                    surplus = float(
                        str(surplus_raw).replace("$", "").replace(",", "").strip()
                    )
                except (ValueError, AttributeError):
                    surplus = 0.0

                try:
                    # Step 1: Go to homepage
                    page.goto("https://www.sumterpa.com/", wait_until="networkidle")

                    # Step 2: Click menu -> Record Search
                    page.wait_for_selector(
                        "a.dashicons-search.mega-menu-link", timeout=10000
                    )
                    page.click("a.dashicons-search.mega-menu-link")
                    page.wait_for_selector(
                        "a.mega-menu-link[href*='PageType=Search']", timeout=10000
                    )
                    page.click("a.mega-menu-link[href*='PageType=Search']")
                    page.wait_for_timeout(500)

                    # Accept modal if it appears
                    try:
                        page.wait_for_selector(
                            "a.btn.btn-primary.button-1", timeout=3000
                        )
                        page.click("a.btn.btn-primary.button-1")
                        page.wait_for_timeout(500)
                    except TimeoutError:
                        pass

                    # Step 3: Enter parcel
                    page.wait_for_selector(
                        "#ctlBodyPane_ctl02_ctl01_txtParcelID", timeout=10000
                    )
                    page.fill("#ctlBodyPane_ctl02_ctl01_txtParcelID", parcel)

                    # Step 4: Click search
                    page.click("#ctlBodyPane_ctl02_ctl01_btnSearch")
                    page.wait_for_load_state("networkidle")

                    # Step 5: Wait for table and match sale date
                    try:
                        page.wait_for_selector(
                            "#ctlBodyPane_ctl07_ctl01_grdSales tbody tr", timeout=10000
                        )
                        sale_price = self._match_sale_date(page, sale_date_pdf)

                        if sale_price is not None:
                            record.update(
                                {
                                    "sale_price": sale_price,
                                    "amount_owed": sale_price - surplus,
                                    "status": "done",
                                }
                            )
                        else:
                            record.update(
                                {
                                    "sale_price": None,
                                    "amount_owed": None,
                                    "status": "no_data",
                                }
                            )

                    except PlaywrightTimeoutError:
                        logger.warning(
                            f"Timeout loading sales table for parcel {parcel}"
                        )
                        record.update(
                            {
                                "sale_price": None,
                                "amount_owed": None,
                                "status": "failed",
                            }
                        )

                    except Exception:
                        logger.exception(
                            f"Unexpected error parsing sales table for parcel {parcel}"
                        )
                        record.update(
                            {
                                "sale_price": None,
                                "amount_owed": None,
                                "status": "failed",
                            }
                        )

                except Exception:
                    logger.exception(f"Failed parcel {parcel} at main scraping step")
                    record.update(
                        {"sale_price": None, "amount_owed": None, "status": "failed"}
                    )

                saved_data.append(record)
                self.save_progress(saved_data)
                self.save_csv(saved_data)
                logger.info(f"Saved progress for parcel {parcel}")

                page.wait_for_timeout(2000)

            browser.close()
        return records

    def _match_sale_date(self, page, sale_date_pdf):
        try:
            dt = datetime.strptime(sale_date_pdf, "%m/%d/%Y")
            normalized = f"{dt.month}/{dt.day}/{dt.year}"
        except (ValueError, TimeoutError):
            normalized = None

        rows = page.query_selector_all("#ctlBodyPane_ctl07_ctl01_grdSales tbody tr")

        tax_deed_price = None

        for row in rows:
            cells = row.query_selector_all("th, td")
            if len(cells) < 3:
                continue

            sale_date_site = cells[0].inner_text().strip()
            price_text = cells[1].inner_text().strip()
            instrument = cells[2].inner_text().strip().upper()

            numeric = re.sub(r"[^\d.]", "", price_text)
            price_value = float(numeric) if numeric else None

            # First priority: exact sale date match
            if normalized and sale_date_site == normalized:
                return price_value

            # Fallback: TAX DEED instrument
            if instrument == "TAX DEED" and price_value:
                tax_deed_price = price_value

        return tax_deed_price
