import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from core.browser import create_driver
import yaml
import time
from selenium.webdriver.common.by import By

config_path = Path('sites/states/arizona/yuma/config.yaml')
with open(config_path, 'r') as f:
    config = yaml.safe_load(f)

driver = None
try:
    driver = create_driver(config['scraping'])
    
    url = config['site']['url']
    print(f"Navigating to {url}")
    driver.get(url)
    time.sleep(3)
    
    # Look for tables
    tables = driver.find_elements(By.TAG_NAME, 'table')
    print(f"\nFound {len(tables)} tables on the page")
    
    for i, table in enumerate(tables):
        print(f"\n=== Table {i+1} ===")
        rows = table.find_elements(By.TAG_NAME, 'tr')
        print(f"Rows: {len(rows)}")
        
        if rows:
            # Print first few rows
            for j, row in enumerate(rows[:5]):
                cells = row.find_elements(By.TAG_NAME, 'td')
                if not cells:
                    cells = row.find_elements(By.TAG_NAME, 'th')
                
                cell_text = [cell.text.strip() for cell in cells]
                print(f"  Row {j}: {cell_text}")
    
    # Look for any data with keywords from the expected columns
    keywords = ['PARCEL', 'YEAR', 'EXCESS', 'OWNER', 'LETTER', 'AMOUNT']
    
    page_text = driver.page_source
    print(f"\n=== Searching for column keywords ===")
    for keyword in keywords:
        if keyword in page_text:
            print(f"✓ Found '{keyword}' in page")
        else:
            print(f"✗ Not found '{keyword}'")
    
    # Save the page source for inspection
    with open('page_structure_debug.html', 'w', encoding='utf-8') as f:
        f.write(driver.page_source)
    print(f"\nPage source saved to page_structure_debug.html")
    
finally:
    if driver:
        driver.quit()
