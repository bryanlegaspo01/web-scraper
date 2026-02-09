import os
import json
import yaml
import time
from .scraper import ClarkScraper
from .parser import ClarkParser
from .serializer import ClarkSerializer
import core.browser as browser

def main():
    # Load Config with better pathing
    base_dir = os.path.dirname(os.path.abspath(__file__))
    config_path = os.path.join(base_dir, 'config.yaml')
    
    if not os.path.exists(config_path):
        print(f"ERROR: config.yaml not found at {config_path}")
        return

    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

    # Safety check: Stop if the file was empty
    if config is None:
        print("ERROR: config.yaml is empty. Please add the site URL and settings.")
        return

    # Start Browser
    pw, browser_instance, context, page = browser.create_browser_session()
    
    # ... rest of your code stays the same ...

    try:
        # Initialize
        scraper = ClarkScraper(config, page)
        parser = ClarkParser()
        serializer = ClarkSerializer()

        # 1. Scrape (Iterate all 44 pages)
        raw_html_pages = scraper.scrape()
        
        # 2. Parse
        print(f"Parsing data from {len(raw_html_pages)} pages...")
        parsed_data = parser.parse(raw_html_pages)
        
        # 3. Serialize & Save
        final_leads = []
        for item in parsed_data['items']:
            lead = serializer.serialize(item)
            lead['scraped_date'] = time.strftime("%Y-%m-%d")
            final_leads.append(lead)
            
        # 4. Save to Single JSON File
        output_dir = os.path.join("data", "nevada", "clark")
        os.makedirs(output_dir, exist_ok=True)
        
        output_file = os.path.join(output_dir, "clark_results.json")
        with open(output_file, 'w') as f:
            json.dump(final_leads, f, indent=4)
            
        print(f"SUCCESS: Saved {len(final_leads)} leads to {output_file}")

    finally:
        context.close()
        browser_instance.close()
        pw.stop()

if __name__ == "__main__":
    main()