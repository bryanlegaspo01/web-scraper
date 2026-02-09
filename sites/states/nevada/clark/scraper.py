import time
import random
from core.base.scraper import BaseScraper
from .selectors import Selectors

class ClarkScraper(BaseScraper):
    def __init__(self, config, page):
        """Explicitly initialize Playwright page for this county scraper"""
        self.config = config
        self.page = page

    def scrape(self):
        url = self.config['site']['url']
        all_pages_html = []
        
        print(f"Navigating to: {url}")
        
        # Wait for 'networkidle' to ensure background data is fetched
        self.page.goto(url, timeout=60000, wait_until="networkidle")
        
        print("Waiting for grid to appear...")
        time.sleep(7) 

        try:
            # Wait for 'attached' state as Kendo UI can be finicky during render
            self.page.wait_for_selector(Selectors.GRID, timeout=45000, state="attached")
            print("Grid found successfully!")
        except Exception as e:
            print(f"Timeout: Could not find {Selectors.GRID}. Taking debug screenshot...")
            self.page.screenshot(path="clark_error_debug.png")
            return []

        page_num = 1
        
        while True:
            print(f"--- Scraping Page {page_num} ---")
            
            # Resolve strict mode by targeting the first instance in the main grid
            next_btn = self.page.locator(Selectors.NEXT_BTN).first
            
            # Ensure rows are visible before grabbing content
            self.page.wait_for_selector(Selectors.ROWS, timeout=10000)
            
            html = self.page.content()
            all_pages_html.append(html)
            
            # End of list detection using the 'k-disabled' class
            class_text = next_btn.get_attribute("class")
            if "k-disabled" in (class_text or ""):
                print("End of list reached (Next button disabled).")
                break
            
            # Click and wait for the new data to load
            next_btn.click()
            page_num += 1
            
            # Random wait to look human
            wait_time = random.uniform(self.config['settings']['wait_min'], self.config['settings']['wait_max'])
            time.sleep(wait_time)
            
        return all_pages_html