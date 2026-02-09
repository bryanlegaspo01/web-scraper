"""Richland County scraper runner"""
import json
import csv
import logging
import yaml
from pathlib import Path
from datetime import datetime
from .scraper import Scraper
from .parser import Parser
from .serializer import Serializer


PROJECT_ROOT = Path(__file__).resolve().parents[4]


def main():
    log_dir = PROJECT_ROOT / 'logs' / 'ohio' / 'richland'
    log_dir.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_dir / f"{datetime.now().strftime('%Y-%m-%d')}.log"),
            logging.StreamHandler(),
        ],
    )
    logger = logging.getLogger(__name__)

    logger.info("=" * 60)
    logger.info("Richland County Surplus Funds Scraper")
    logger.info("=" * 60)

    config_path = Path(__file__).parent / 'config.yaml'
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)

    data_dir = PROJECT_ROOT / 'data' / 'ohio' / 'richland'
    data_dir.mkdir(parents=True, exist_ok=True)

    try:
        scraper = Scraper(config)
        raw_html = scraper.scrape()

        if not raw_html:
            logger.warning("No HTML content returned")
            return

        parser = Parser()
        parsed_data = parser.parse(raw_html)

        items = parsed_data.get('items', [])
        if not items:
            logger.warning("No records found")
            return

        logger.info(f"Parsed {len(items)} records")

        serializer = Serializer()
        output_data = serializer.serialize(parsed_data)

        output_json = Path(__file__).parent / 'output.json'
        with open(output_json, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
        logger.info(f"JSON saved to {output_json}")

        timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
        json_file = data_dir / f"richland_{timestamp}.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)

        csv_file = data_dir / f"richland_{timestamp}.csv"
        csv_data = serializer.to_csv_format(items)

        if csv_data:
            with open(csv_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=csv_data[0].keys())
                writer.writeheader()
                writer.writerows(csv_data)

        logger.info("=" * 60)
        logger.info(f"Complete! {len(items)} records scraped")
        logger.info(f"JSON: {json_file}")
        logger.info(f"CSV:  {csv_file}")
        logger.info("=" * 60)

    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        raise


if __name__ == "__main__":
    main()
