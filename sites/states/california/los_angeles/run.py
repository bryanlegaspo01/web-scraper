"""Standalone runner for Los Angeles County scraper"""
import yaml
from pathlib import Path
from core.browser import create_driver
from core.logger import get_logger
from .scraper import LosAngelesScraper
from .parser import LosAngelesParser
from .serializer import LosAngelesSerializer

def main():
    """Run LA County scraper independently"""
    base_path = Path(__file__).parent

    # Load config
    with open(base_path / 'config.yaml') as f:
        config = yaml.safe_load(f)

    logger = get_logger('california.los_angeles')
    logger.info("Starting Los Angeles County scraper")

    # Run scraper
    driver = create_driver(config)
    try:
        scraper = LosAngelesScraper(config, driver)
        raw_data = scraper.scrape()

        parser = LosAngelesParser()
        parsed_data = parser.parse(raw_data)

        serializer = LosAngelesSerializer()
        final_data = serializer.serialize(parsed_data)

        logger.info(f"Scraped {len(final_data.get('items', []))} items")
    finally:
        driver.quit()

if __name__ == '__main__':
    main()
