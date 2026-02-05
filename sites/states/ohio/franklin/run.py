"""Standalone runner for Franklin County scraper"""
import yaml
import json
from pathlib import Path
from datetime import datetime, timezone

from core.browser import create_driver
from core.logger import get_logger
from .scraper import FranklinScraper
from .parser import FranklinParser
from .serializer import FranklinSerializer


def main():
    """Run Franklin County scraper independently"""
    base_path = Path(__file__).parent

    # Load config
    with open(base_path / 'config.yaml') as f:
        config = yaml.safe_load(f)

    logger = get_logger('ohio.franklin')
    logger.info("=" * 60)
    logger.info("Starting Franklin County Unclaimed Sales Proceeds scraper")
    logger.info("=" * 60)

    driver = None
    try:
        # Create WebDriver
        driver = create_driver(config)
        
        # Run scraper
        scraper = FranklinScraper(config, driver)
        raw_html = scraper.scrape()
        logger.info("Scraping completed successfully")

        # Parse HTML
        parser = FranklinParser()
        parsed_data = parser.parse(raw_html)
        logger.info(f"Parsed {len(parsed_data.get('items', []))} items")

        # Serialize for backend
        serializer = FranklinSerializer()
        final_data = serializer.serialize(parsed_data)
        logger.info("Data serialization completed")

        # Save output
        output_dir = Path(config['output']['data_dir'])
        output_dir.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now(timezone.utc).strftime('%Y-%m-%d')
        output_file = output_dir / f'{timestamp}.json'
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(final_data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Data saved to {output_file}")
        
        # Print summary
        logger.info("=" * 60)
        logger.info("Scraping Complete!")
        summary = final_data.get("metadata") or {}
        if not summary:
            logger.warning("Serialized output missing metadata; using fallback summary values")
        total_records = summary.get("total_records", len(final_data.get("items", [])))
        total_amount = summary.get("total_amount", 0)
        average_amount = summary.get("average_amount", 0)
        logger.info(f"Total records: {total_records}")
        logger.info(f"Total amount: ${total_amount:,.2f}")
        logger.info(f"Average per record: ${average_amount:,.2f}")
        logger.info("=" * 60)

    except Exception as e:
        logger.error(f"Error during scraping: {str(e)}", exc_info=True)
        raise
    finally:
        if driver:
            driver.quit()
            logger.info("WebDriver closed")


if __name__ == '__main__':
    main()