import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))

from core.browser import create_driver
from sites.states.arizona.yuma.scraper import Scraper
from sites.states.arizona.yuma.parser import Parser
import yaml

config_path = Path('sites/states/arizona/yuma/config.yaml')
with open(config_path, 'r') as f:
    config = yaml.safe_load(f)

driver = None
try:
    driver = create_driver(config['scraping'])
    scraper = Scraper(config, driver)
    scraped_data = scraper.scrape()
    
    # Debug: Print trustee_sale CSV structure
    print("\n=== TRUSTEE SALE CSV ===")
    csv_content = scraped_data['trustee_sale_csv']
    lines = csv_content.splitlines()
    
    print(f"Total lines: {len(lines)}")
    print("\nFirst 10 lines:")
    for i, line in enumerate(lines[:10]):
        print(f"{i}: {line[:100]}")
    
    # Parse and check headers
    import csv
    print("\nTrying to find header...")
    for idx, line in enumerate(lines):
        if 'CASE #' in line.upper() or 'HOME OWNER' in line.upper():
            print(f"Found header at line {idx}: {line[:120]}")
            # Parse from here
            reader = csv.DictReader(lines[idx:])
            print(f"Fieldnames: {reader.fieldnames}")
            count = 0
            for row in reader:
                count += 1
                if count <= 3:
                    print(f"Row {count}: {dict(list(row.items())[:3])}")  # Show first 3 fields
            print(f"Total rows parsed: {count}")
            break
    
finally:
    if driver:
        driver.quit()
