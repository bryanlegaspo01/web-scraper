"""Standalone runner for Mohave County scraper"""
import yaml
import json
from pathlib import Path
from datetime import datetime
from core.browser import create_driver
from core.logger import get_logger
from .scraper import MohaveScraper
from .parser import MohaveParser
from .serializer import MohaveSerializer

def main():
    """Run Mohave County scraper independently"""
    base_path = Path(__file__).parent

    # Load config
    with open(base_path / 'config.yaml') as f:
        config = yaml.safe_load(f)

    logger = get_logger('arizona.mohave')
    logger.info("Starting Mohave County scraper")

    # Run scraper
    driver = create_driver(config)
    try:
        print("Scanning...")
        
        scraper = MohaveScraper(config, driver)
        raw_data = scraper.scrape()

        parser = MohaveParser()
        parsed_data = parser.parse(raw_data)

        serializer = MohaveSerializer()
        final_data = serializer.serialize(parsed_data)

        print("Done scanning.")
        
        logger.info(f"Scraped {len(final_data.get('items', []))} items")
        
        # Save to JSON file
        print("Saving to JSON...")
        
        # Create output directory: data/arizona/mohave/
        # Go up 4 levels from mohave folder to project root
        project_root = base_path.parent.parent.parent.parent
        output_dir = project_root / 'data' / 'arizona' / 'mohave'
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Create filename with current date: YYYY-MM-DD.json
        current_date = datetime.now().strftime('%Y-%m-%d')
        output_file = output_dir / f'{current_date}.json'
        
        # Save data
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(final_data, f, indent=2, ensure_ascii=False)
        
        print(f"Saved to JSON in {output_file}")
        
        logger.info(f"Data saved to {output_file}")
        
    finally:
        driver.quit()

if __name__ == '__main__':
    main()
