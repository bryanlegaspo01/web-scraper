import requests
from pathlib import Path
import pdfplumber
import bs4
from playwright.sync_api import sync_playwright
import time
from .parser import MarionParser
from .serializer import MarionSerializer


class MarionScraper:
    def __init__(self, config):
        self.config = config
        self.parser = MarionParser()
        self.serializer = MarionSerializer()

    # =====================================================
    # MAIN RUN
    # =====================================================

    def run(self):

        print("Starting Marion scraper...")

        pdf_url = self.get_latest_pdf_url()
        print("PDF URL:", pdf_url)

        pdf_records = self.extract_pdf_data(pdf_url)
        print(f"Found {len(pdf_records)} parcels in PDF")

        all_records = []

        json_file = Path(self.config["output"]["dataset_json"])
        csv_file = Path(self.config["output"]["dataset_csv"])

        # ⭐ OPEN PLAYWRIGHT ONLY ONCE (FAST)
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()

            page.goto(
                "https://nvweb.marioncountyclerk.org/browserviewtd/", timeout=60000
            )

            print("Property site opened")

            for idx, record in enumerate(pdf_records, start=1):
                parcel_number = record["parcel_number"]

                try:
                    property_info = self.get_property_details(page, parcel_number)
                except Exception as e:
                    print(f"[Warning] Failed property fetch {parcel_number}: {e}")
                    property_info = {}

                merged_record = {**record, **property_info}
                all_records.append(merged_record)

                # Save progress every parcel
                self.serializer.save_json(all_records, json_file)
                self.serializer.save_csv(all_records, csv_file)

                print(f"{idx}/{len(pdf_records)} processed → {parcel_number}")
                time.sleep(1)

            browser.close()

        print("Scraping complete.")

    # =====================================================
    # HELPERS
    # =====================================================

    def clean_money(self, value):
        if not value:
            return None
        return value.replace("$", "").replace(",", "").strip()

    def looks_like_money(self, value):
        if not value:
            return False
        v = self.clean_money(value)
        return v.replace(".", "").isdigit()

    def looks_like_parcel(self, value):
        if not value:
            return False
        return value.replace("-", "").isdigit()

    # =====================================================
    # PDF SECTION
    # =====================================================

    def get_latest_pdf_url(self):

        url = self.config["urls"]["listing"]["surplus_pdf_page"]

        res = requests.get(url, timeout=self.config["timeouts"]["request_seconds"])
        res.raise_for_status()

        soup = bs4.BeautifulSoup(res.text, "html.parser")

        link = soup.select_one("a[href*='Tax-Deeds-Surplus']")
        if not link:
            raise Exception("PDF link not found")

        return link["href"]

    # -----------------------------

    def extract_pdf_data(self, pdf_url):

        print("Downloading PDF...")

        pdf_path = Path(self.config["output"]["dataset_pdf"])

        resp = requests.get(pdf_url, timeout=60)
        resp.raise_for_status()
        pdf_path.write_bytes(resp.content)

        print("Parsing PDF...")

        records = []

        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                table = page.extract_table()

                if table:
                    for row in table:
                        if not row:
                            continue

                        parcel = None
                        balance = None

                        for cell in row:
                            if self.looks_like_parcel(cell):
                                parcel = cell
                            if self.looks_like_money(cell):
                                balance = self.clean_money(cell)

                        if parcel:
                            records.append(
                                {
                                    "sale_number": row[0] if len(row) > 0 else None,
                                    "sale_date": row[1] if len(row) > 1 else None,
                                    "tax_number": row[2] if len(row) > 2 else None,
                                    "parcel_number": parcel,
                                    "current_balance": balance,
                                }
                            )

                else:
                    text = page.extract_text()
                    if not text:
                        continue

                    for line in text.splitlines():
                        cols = line.split()

                        parcel = None
                        balance = None

                        for col in cols:
                            if self.looks_like_parcel(col):
                                parcel = col
                            if self.looks_like_money(col):
                                balance = self.clean_money(col)

                        if parcel:
                            records.append(
                                {
                                    "sale_number": cols[0] if len(cols) > 0 else None,
                                    "sale_date": cols[1] if len(cols) > 1 else None,
                                    "tax_number": cols[2] if len(cols) > 2 else None,
                                    "parcel_number": parcel,
                                    "current_balance": balance,
                                }
                            )

        return records

    # =====================================================
    # PROPERTY LOOKUP
    # =====================================================
    def get_property_details(self, page, parcel_number):
        """Fetch property details for a given parcel number from Marion County Clerk site."""

        data = {
            "sales_amount": None,
            "amount_owed": None,
            "status": None,
            "sale_date": None,
        }

        print(f"Processing parcel → {parcel_number}")

        def get_col_text(row, colid):
            try:
                text = row.locator(f"div[colid='{colid}']").text_content()
                return text.strip() if text else None
            except Exception:
                return None

        page.locator("a.ng-binding", has_text="Parcel Number").first.click()
        page.wait_for_timeout(1000)

        input_selector = "#txtParcelValueAlpha"
        page.wait_for_selector(input_selector)
        page.locator(input_selector).fill(parcel_number)

        search_button_selector = (
            "body > div:nth-child(1) > div.ng-isolate-scope > div > div.tab-pane.ng-scope.active "
            "> div > div.ng-isolate-scope > div > div.tab-pane.ng-scope.active > form > div > div > button:nth-child(2)"
        )
        page.wait_for_selector(search_button_selector, timeout=20000)
        search_button = page.locator(search_button_selector)
        search_button.scroll_into_view_if_needed()
        search_button.click(force=True)

        page.wait_for_selector("div[colid='deed_status']", timeout=20000)
        page.wait_for_timeout(2000)

        rows = page.locator("div.ag-row")
        for i in range(rows.count()):
            row = rows.nth(i)
            status = get_col_text(row, "deed_status")
            if status == "SOLD":
                data["status"] = status
                data["amount_owed"] = get_col_text(row, "trans_amt")
                data["sales_amount"] = get_col_text(row, "bid_amt")
                data["sale_date"] = get_col_text(row, "sale_date")
                break

        try:
            search_tab_selector = "body > div:nth-child(1) > div.ng-isolate-scope > ul > li:nth-child(1) > a"
            page.wait_for_selector(search_tab_selector, timeout=10000)
            page.locator(search_tab_selector).click()
            page.wait_for_timeout(1500)
        except Exception as e:
            print("Warning: Failed to return to search tab:", e)

        return data
