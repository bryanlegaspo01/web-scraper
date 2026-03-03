import os
import json
import yaml
import time
import random
from .scraper import ClarkScraper
from .parser import ClarkParser
from .serializer import ClarkSerializer
from core.browser import create_driver

def main():
    print("--- SCRAPER STARTING ---")
    base_dir = os.path.dirname(os.path.abspath(__file__))
    config_path = os.path.join(base_dir, 'config.yaml')
    
    if not os.path.exists(config_path):
        print(f"ERROR: config.yaml not found at {config_path}")
        return

    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

    if config is None:
        print("ERROR: config.yaml is empty.")
        return

    # Use the mentor's factory with browser_settings from config
    print("Starting browser via standard factory...")
    driver = create_driver(config.get("browser_settings", {}))

    try:
        scraper = ClarkScraper(config, driver)
        parser = ClarkParser()
        serializer = ClarkSerializer()

        # STAGE 1: Scrape Treasurer
        print("Stage 1: Scraping Treasurer list...")
        raw_html_pages = scraper.scrape()
        parsed_data = parser.parse(raw_html_pages)
        
        # STAGE 2: Enrichment
        final_leads = []
        print(f"Stage 2: Starting enrichment for {len(parsed_data['items'])} leads...")
        
        for item in parsed_data['items']:
            extra_info = scraper.enrich_data(item['parcel_id'])
            if extra_info:
                item.update(extra_info)
            
            lead = serializer.serialize(item)
            lead['scraped_date'] = time.strftime("%Y-%m-%d")
            final_leads.append(lead)
            time.sleep(random.uniform(2, 4))

        # STAGE 3: Save
        output_dir = os.path.join("data", "nevada", "clark")
        os.makedirs(output_dir, exist_ok=True)
        output_file = os.path.join(output_dir, "clark_enriched_results.json")
        with open(output_file, 'w') as f:
            json.dump(final_leads, f, indent=4)
            
        print(f"--- SUCCESS: Saved {len(final_leads)} enriched leads ---")

    except Exception as e:
        print(f"CRITICAL ERROR: {e}")
    finally:
        print("Closing browser session...")
        driver.quit() # Standardized cleanup

if __name__ == "__main__":
    main()
