import sys
from pathlib import Path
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
    
    # Save the raw affidavit data to inspect
    with open('sample_download.txt', 'w') as f:
        content = scraped_data['affidavit_csv']
        f.write(f"Content type indicators:\n")
        f.write(f"First 200 chars: {repr(content[:200])}\n")
        f.write(f"Is PDF: {content.startswith('%PDF')}\n")
        f.write(f"Is CSV: {',' in content[:100]}\n")
    
    print("Sample download file saved to sample_download.txt")
    
finally:
    if driver:
        driver.quit()
