import time
import random
from core.base.scraper import BaseScraper
from .selectors import Selectors

class ClarkScraper(BaseScraper):
    def __init__(self, config, driver):
        self.config = config
        self.driver = driver
        # Mentor's wrapper exposes the raw page here
        self.page = driver._page 
        self.assessor_url = "https://maps.clarkcountynv.gov/assessor/AssessorParcelDetail/pcl.aspx"

    def scrape(self):
        url = self.config['site']['url']
        all_pages_html = []
        
        print(f"Navigating to Treasurer Site: {url}")
        self.driver.get(url) # Using driver's unified get method
        
        print("Waiting for grid to appear...")
        time.sleep(7) 

        try:
            self.page.wait_for_selector(Selectors.GRID, timeout=45000, state="attached")
            print("Grid found successfully!")
        except Exception as e:
            print(f"Timeout: Could not find grid. Taking debug screenshot...")
            self.page.screenshot(path="clark_error_debug.png")
            return all_pages_html

        page_num = 1
        while True:
            print(f"--- Scraping Treasurer Page {page_num} ---")
            self.page.wait_for_selector(Selectors.ROWS, timeout=10000)
            
            html = self.driver.page_source # Using driver's unified content method
            all_pages_html.append(html)
            
            next_btn = self.page.locator(Selectors.NEXT_BTN).first
            class_text = next_btn.get_attribute("class")
            
            if "k-disabled" in (class_text or ""):
                print("End of list reached.")
                break
            
            next_btn.click()
            page_num += 1
            time.sleep(random.uniform(self.config['settings']['wait_min'], self.config['settings']['wait_max']))
            
        return all_pages_html

    def enrich_data(self, parcel_id):
        print(f"Enriching Parcel: {parcel_id}...")
        try:
            # Start fresh at Search Page
            self.driver.get(self.assessor_url)
            
            clean_id = parcel_id.replace("-", "")
            self.page.fill(Selectors.SEARCH_INPUT, clean_id)
            self.page.click(Selectors.SEARCH_SUBMIT)
            
            self.page.wait_for_selector(Selectors.LBL_OWNER, timeout=15000)
            
            mailing_address = f"{self.page.inner_text(Selectors.LBL_ADDR1)}, {self.page.inner_text(Selectors.LBL_ADDR2)}, {self.page.inner_text(Selectors.LBL_ADDR3)}".strip()
            sale_price = self.page.inner_text(Selectors.LBL_SALE_PRICE)
            location = self.page.inner_text(Selectors.LBL_LOCATION)
            sale_date = self.page.inner_text(Selectors.LBL_SALE_DATE)

            self.page.click(Selectors.BTN_OWNER_HISTORY)
            self.page.wait_for_selector(Selectors.HIST_CURRENT_OWNER, timeout=15000)
            
            current_owner = self.page.inner_text(Selectors.HIST_CURRENT_OWNER)
            
            return {
                "mailing_address": mailing_address,
                "current_owner_assessor": current_owner,
                "last_sale_price": sale_price,
                "last_sale_date": sale_date,
                "location": location
            }
        except Exception as e:
            print(f"Failed to enrich {parcel_id}: {e}")
            return None
