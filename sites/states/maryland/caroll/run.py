"""Standalone runner for Carroll County scraper"""
import yaml
import json
import os
from datetime import datetime
from pathlib import Path
from core.browser import create_driver
from core.logger import get_logger
from .scraper import CarollScraper
from .parser import CarollParser
from .serializer import CarollSerializer

def main():
    """Run Carroll County scraper independently"""
    base_path = Path(__file__).parent

    # Load config
    with open(base_path / 'config.yaml') as f:
        config = yaml.safe_load(f)

    logger = get_logger('maryland.caroll')
    logger.info("Starting Carroll County scraper")

    # Run scraper
    driver = create_driver(config)
    try:
        scraper = CarollScraper(config, driver)
        raw_data = scraper.scrape()

        parser = CarollParser()
        parsed_data = parser.parse(raw_data)

        serializer = CarollSerializer()
        final_data = serializer.serialize(parsed_data)

        # Save results to file
        data_dir = Path(config['output']['data_dir'])
        data_dir.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime('%Y-%m-%d')
        output_file = data_dir / f"{timestamp}.json"
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(final_data, f, indent=2, ensure_ascii=False)

        logger.info(f"Scraped {len(final_data.get('items', []))} items. Results saved to {output_file}")
    except Exception as e:
        logger.error(f"Error during execution: {e}")
        raise
    finally:
        driver.quit()

if __name__ == '__main__':
    main()
