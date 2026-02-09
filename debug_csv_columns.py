import sys
from pathlib import Path
import csv
from io import StringIO
import json

# Load the latest output to examine the CSV
json_file = Path('data/arizona/yuma/2026-02-09.json')
with open(json_file) as f:
    data = json.load(f)

print("=" * 60)
print("Analysis of scraper output")
print("=" * 60)
print(f"Total items: {len(data['items'])}")
print(f"Record counts: {data['metadata']['record_counts']}")

# Print sample of first item
if data['items']:
    print("\nFirst item structure:")
    print(json.dumps(data['items'][0], indent=2))

# Now let's examine what was actually scraped by looking at the raw CSV
# We need to re-run the scraper to capture the CSV text
print("\n" + "=" * 60)
print("Running scraper again with CSV debugging...")
print("=" * 60)

sys.path.insert(0, str(Path(__file__).parent))

from core.browser import create_driver
from sites.states.arizona.yuma.scraper import Scraper
import yaml

config_path = Path('sites/states/arizona/yuma/config.yaml')
with open(config_path, 'r') as f:
    config = yaml.safe_load(f)

driver = None
try:
    driver = create_driver(config['scraping'])
    scraper = Scraper(config, driver)
    scraped_data = scraper.scrape()
    
    # Print CSV headers for each document
    for doc_type in ['affidavit_csv', 'state_deeded_csv', 'trustee_sale_csv']:
        csv_text = scraped_data[doc_type]
        reader = csv.DictReader(StringIO(csv_text))
        
        print(f"\n{doc_type}:")
        print(f"  Column names: {reader.fieldnames}")
        print(f"  First row: {next(reader) if reader.fieldnames else 'None'}")
        
finally:
    if driver:
        driver.quit()
