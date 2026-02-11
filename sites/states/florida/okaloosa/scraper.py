from core.base.scraper import BaseScraper
import time
import logging
from typing import List, Dict
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC



class Scraper(BaseScraper):
    def __init__(self, config, driver):
        super().__init__(config, driver)
        self.logger = logging.getLogger(__name__)
        
    def scrape(self) -> List[Dict[str, str]]:
        self.logger.info("Starting scrape")
        
        # Load page
        self.driver.get(self.config['site']['url'])
        self.logger.info("Waiting for PowerBI to load...")
        time.sleep(8)
        
        # Wait for table
        WebDriverWait(self.driver, 20).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "div[role='grid']"))
        )
        time.sleep(2)
        
        # Get all rows
        rows = self.driver.find_elements(By.CSS_SELECTOR, "div[role='row']")
        self.logger.info(f"Found {len(rows)} rows")
        
        records = []
        headers_found = False
        
        for row in rows:
            try:
                cells = row.find_elements(By.CSS_SELECTOR, "div[role='gridcell'], div[role='columnheader']")
                cell_texts = [c.text.strip() for c in cells]
                
                if len(cell_texts) < 6:
                    continue
                
                # Skip header row
                if not headers_found:
                    if any(word in cell_texts[1].lower() for word in ['tax deed', 'number']):
                        self.logger.info(f"Headers: {cell_texts[:7]}")
                        headers_found = True
                        continue
                
                # Extract record
                record = {
                    'tax_deed_number': cell_texts[1],
                    'parcel': cell_texts[2],
                    'sale_date': cell_texts[3],
                    'balance': cell_texts[4],
                    'advertised_owner': cell_texts[5],
                    'status': cell_texts[6] if len(cell_texts) > 6 else ''
                }
                
                if record['tax_deed_number'] and record['parcel']:
                    records.append(record)
                    
            except:
                continue
        
        self.logger.info(f"Scraped {len(records)} records")
        if records:
            self.logger.info(f"Sample: {records[0]}")
        
        return records