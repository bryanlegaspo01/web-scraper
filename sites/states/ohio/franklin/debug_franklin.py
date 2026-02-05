"""Debug script for Franklin County scraper"""
import yaml
from pathlib import Path
from core.browser import create_driver
from core.logger import get_logger
from scraper import FranklinScraper
from parser import FranklinParser

def debug_scraper():
    """Debug each step of the scraping process"""
    
    print("=" * 60)
    print("FRANKLIN COUNTY SCRAPER - DEBUG MODE")
    print("=" * 60)
    
    # Load config
    base_path = Path('sites/states/ohio/franklin')
    with open(base_path / 'config.yaml') as f:
        config = yaml.safe_load(f)
    
    logger = get_logger('ohio.franklin.debug')
    driver = None
    
    try:
        # Step 1: Create driver
        print("\n[STEP 1] Creating WebDriver...")
        driver = create_driver(config)
        print("✓ WebDriver created successfully")
        
        # Step 2: Scrape HTML
        print("\n[STEP 2] Scraping HTML from URL...")
        print(f"URL: {config['site']['url']}")
        
        scraper = FranklinScraper(config, driver)
        raw_html = scraper.scrape()
        
        print(f"✓ HTML retrieved")
        print(f"  - HTML length: {len(raw_html)} characters")
        print(f"  - First 200 chars: {raw_html[:200]}...")
        
        # Save raw HTML for inspection
        with open('debug_raw.html', 'w', encoding='utf-8') as f:
            f.write(raw_html)
        print(f"✓ Raw HTML saved to: debug_raw.html")
        
        # Step 3: Check for table
        print("\n[STEP 3] Checking for table in HTML...")
        if '<table' in raw_html.lower():
            print("✓ Table tag found in HTML")
            table_count = raw_html.lower().count('<table')
            print(f"  - Number of <table> tags: {table_count}")
        else:
            print("✗ NO TABLE TAG FOUND IN HTML!")
            print("  This means the page structure might be different")
        
        # Step 4: Parse HTML
        print("\n[STEP 4] Parsing HTML...")
        parser = FranklinParser()
        parsed_data = parser.parse(raw_html)
        
        items = parsed_data.get('items', [])
        print(f"  - Records found: {len(items)}")
        
        if len(items) > 0:
            print("✓ Data successfully parsed!")
            print(f"\n[SAMPLE] First record:")
            import json
            print(json.dumps(items[0], indent=2))
        else:
            print("✗ NO RECORDS PARSED!")
            print("\nPossible issues:")
            print("  1. Table structure is different than expected")
            print("  2. Table is loaded dynamically via JavaScript")
            print("  3. Selectors are incorrect")
            print("  4. Page requires authentication or has changed")
        
        # Step 5: Additional checks
        print("\n[STEP 5] Additional checks...")
        
        # Check for common indicators
        if 'case number' in raw_html.lower():
            print("✓ 'CASE NUMBER' text found in HTML")
        else:
            print("✗ 'CASE NUMBER' not found - table headers might be different")
        
        if 'plaintiff' in raw_html.lower():
            print("✓ 'PLAINTIFF' text found in HTML")
        else:
            print("✗ 'PLAINTIFF' not found")
        
        if 'defendant' in raw_html.lower():
            print("✓ 'DEFENDANT' text found in HTML")
        else:
            print("✗ 'DEFENDANT' not found")
        
        print("\n" + "=" * 60)
        print("DEBUG COMPLETE - Check debug_raw.html for full page source")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n✗ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
    
    finally:
        if driver:
            driver.quit()
            print("\nWebDriver closed")

if __name__ == '__main__':
    debug_scraper()