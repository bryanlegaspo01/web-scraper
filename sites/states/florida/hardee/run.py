import os, time, random, yaml, json
from pathlib import Path
from playwright.sync_api import sync_playwright

from .scraper import HardeeScraper
from .parser import HardeeParser
from .serializer import HardeeSerializer

def main():
    config_path = Path(__file__).parent / 'config.yaml'
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)

    with sync_playwright() as p:
        # Launch optimized for Docker Headless
        browser_instance = p.chromium.launch(
            headless=True, 
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-setuid-sandbox"
            ]
        )
        
        # Standardize environment identity
        context = browser_instance.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
            extra_http_headers={"Accept-Language": "en-US,en;q=0.9"}
        )
        
        page = context.new_page()
        
        # Manual Stealth: Mask the webdriver property
        page.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        all_final_leads = []
        try:
            scraper = HardeeScraper(config, page) 
            parser = HardeeParser() 
            serializer = HardeeSerializer()

            raw_data = scraper.scrape()
            parsed_results = parser.parse(raw_data)
            
            for item in parsed_results['items']:
                final_lead = serializer.serialize(item)
                surplus = final_lead.get('surplus_amount', 0.0)
                
                # Skip placeholder or negative surplus
                if surplus <= 0:
                    continue

                all_final_leads.append({
                    "parcel_id": final_lead.get('parcel_id'),
                    "location": final_lead.get('property_location', 'Unknown'),
                    "current_owner": final_lead['owner_details'].get('current_owner', 'Unknown'),
                    "prior_owner": final_lead['owner_details'].get('prior_owner_human', 'N/A'),
                    "sale_amount": item.get('sale_amount_raw', 'N/A'),
                    "surplus_amount": surplus,
                    "scraped_date": time.strftime("%Y-%m-%d"),
                    "scraped_year": item.get('year', 'Unknown')
                })

            output_dir = Path("data/hardee")
            output_dir.mkdir(parents=True, exist_ok=True)
            with open(output_dir / "hardee_surplus_results.json", 'w') as f:
                json.dump(all_final_leads, f, indent=4)
            
            print(f"\nSUCCESS: {len(all_final_leads)} leads saved.")
            
        finally:
            if 'browser_instance' in locals() and browser_instance.is_connected():
                browser_instance.close()

if __name__ == "__main__":
    main()