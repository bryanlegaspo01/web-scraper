import random
import time
from core.base.scraper import BaseScraper
from .selectors import Selectors

class HardeeScraper(BaseScraper):
    def __init__(self, config, page):
        super().__init__(config, page)
        self.page = page

    def scrape(self):
        url = self.config['site']['url']
        all_property_data = []
        years_to_scrape = ["2025", "2024", "2023", "2022"]

        print("Establishing session cookies...")
        self.page.goto("https://www.hardeeclerk.com/", wait_until="domcontentloaded")
        time.sleep(2)

        for year in years_to_scrape:
            print(f"\n=== PROCESSING YEAR: {year} ===")
            
            # Go to auction page
            self.page.goto(url, wait_until="domcontentloaded", timeout=60000)
            time.sleep(3) 

            try:
                # Wait for the dropdown
                self.page.wait_for_selector(Selectors.YEAR_DROPDOWN_BTN, timeout=15000)
                self.page.locator(Selectors.YEAR_DROPDOWN_BTN).click()
                
                year_btn = self.page.get_by_role("button", name=year, exact=True)
                if year_btn.is_visible():
                    year_btn.click()
                else:
                    print(f"Year button {year} not found.")
                    continue
                
                # --- CONTENT WAIT ---
                print(f"Waiting for {year} data to populate...")
                time.sleep(7) 
                
                # Headless Hack: Force a resize to trigger re-rendering if table is empty
                if self.page.locator(Selectors.PROPERTY_CARD).count() == 0:
                    self.page.set_viewport_size({"width": 1921, "height": 1081})
                    time.sleep(2)

                self.page.wait_for_selector(Selectors.PROPERTY_CARD, timeout=15000)
            except Exception as e:
                print(f"Data loading failed for {year}. Skipping...")
                continue

            processed_parcel_ids = [] 
            
            while True:
                cards = self.page.locator(Selectors.PROPERTY_CARD).all()
                found_new_this_pass = False
                
                for card in cards:
                    card_text = card.inner_text()
                    if "Sold" in card_text:
                        unique_id = card_text[:100].replace('\n', ' ').strip()
                        
                        if unique_id not in processed_parcel_ids:
                            print(f"Enriching: {unique_id}", flush=True)
                            p_html = card.evaluate("el => el.outerHTML")
                            
                            link_elem = card.locator(Selectors.APPRAISER_LINK)
                            if link_elem.count() > 0:
                                appraiser_url = link_elem.get_attribute('href')
                                deep_data = self.get_owner_data_direct(appraiser_url)
                                
                                if deep_data:
                                    all_property_data.append({'year': year, 'primary_html': p_html, **deep_data})
                                
                                # Restore Clerk View
                                self.page.goto(url, wait_until="domcontentloaded")
                                time.sleep(2)
                                self.page.locator(Selectors.YEAR_DROPDOWN_BTN).click()
                                self.page.get_by_role("button", name=year, exact=True).click()
                                time.sleep(3)

                            processed_parcel_ids.append(unique_id)
                            found_new_this_pass = True
                            break 
                
                if not found_new_this_pass: 
                    break
                    
        return all_property_data

    def get_owner_data_direct(self, appraiser_url):
        try:
            self.page.goto(appraiser_url, timeout=60000, wait_until="domcontentloaded")
            
            try:
                agree_btn = self.page.locator(Selectors.AGREE_BUTTON).first
                if agree_btn.is_visible(timeout=5000):
                    agree_btn.click(force=True)
                    time.sleep(2) 
            except: pass 

            self.page.wait_for_selector(Selectors.LOCATION_ROW, timeout=15000)
            location_raw = self.page.locator(Selectors.LOCATION_ROW).locator("span").first.inner_text()
            
            current_owner = "Unknown"
            owner_row = self.page.locator(Selectors.OWNER_ROW).first
            if owner_row.is_visible():
                current_owner = owner_row.locator("span").first.inner_text().strip()

            sale_amount, prior_owner = "N/A", "N/A"
            rows = self.page.locator(Selectors.SALES_TABLE_ROWS)
            
            for i in range(rows.count()):
                row_cells = rows.nth(i).locator("td, th")
                if row_cells.count() > Selectors.COL_INSTRUMENT:
                    instrument = row_cells.nth(Selectors.COL_INSTRUMENT).inner_text().strip()
                    if "TX" in instrument:
                        sale_amount = row_cells.nth(Selectors.COL_SALE_PRICE).inner_text().strip()
                        prior_owner = row_cells.nth(Selectors.COL_GRANTOR).inner_text().strip()
                        if not current_owner or "Unknown" in current_owner:
                            current_owner = row_cells.nth(Selectors.COL_GRANTEE).inner_text().strip()
                        break

            return {
                "mailing_address": location_raw.replace('\n', ', ').strip(),
                "sale_amount": sale_amount,
                "prior_owner_human": prior_owner,
                "current_owner_name": current_owner,
                "secondary_html": self.page.content()
            }
        except Exception as e:
            print(f"⚠️ Enrichment Error: {e}")
            return None