import json
import csv
import logging
from pathlib import Path
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.edge.options import Options
import yaml

try:
    from .scraper import Scraper
    from .parser import Parser
    from .serializer import Serializer
except ImportError:
    from scraper import Scraper
    from parser import Parser
    from serializer import Serializer


PROJECT_ROOT = Path(__file__).resolve().parents[4]


def main():
    
    log_dir = PROJECT_ROOT / 'logs' / 'florida' / 'okaloosa'
    log_dir.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(
                log_dir / f"{datetime.now().strftime('%Y-%m-%d')}.log"
            ),
            logging.StreamHandler()
        ]
    )
    logger = logging.getLogger(__name__)

    logger.info("=" * 60)
    logger.info("Okaloosa County Scraper")
    logger.info("=" * 60)

    
    config_path = Path(__file__).parent / 'config.yaml'
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)

   
    data_dir = PROJECT_ROOT / 'data' / 'florida' / 'okaloosa'
    data_dir.mkdir(parents=True, exist_ok=True)

    driver = None
    try:
      
        options = Options()
        options.add_argument('--start-maximized')
        driver = webdriver.Edge(options=options)
        logger.info("Browser started")
       
        scraper = Scraper(config, driver)
        raw_data = scraper.scrape()

        if not raw_data:
            logger.warning("No data scraped")
            return

        parsed_data = Parser().parse(raw_data)
        output_data = Serializer().serialize(parsed_data)

        timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
        json_file = data_dir / f"okaloosa_{timestamp}.json"

        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2)

        csv_file = data_dir / f"okaloosa_{timestamp}.csv"
        csv_data = Serializer().to_csv_format(output_data['records'])

        with open(csv_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=csv_data[0].keys())
            writer.writeheader()
            writer.writerows(csv_data)

        logger.info("=" * 60)
        logger.info(f"Complete! {len(parsed_data)} records")
        logger.info(f"JSON: {json_file}")
        logger.info(f"CSV: {csv_file}")
        logger.info("=" * 60)

    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        raise

    finally:
        if driver:
            driver.quit()
            logger.info("Browser closed")


if __name__ == "__main__":
    main()
