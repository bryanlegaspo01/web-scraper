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
    """Main entry point - sets up logging, runs scraper/parser, saves output"""
    
    # Setup logging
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

    try:
        # Load configuration
        config_path = Path(__file__).parent / 'config.yaml'
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)

        # Setup output directory
        data_dir = PROJECT_ROOT / 'data' / 'ohio' / 'richland'
        data_dir.mkdir(parents=True, exist_ok=True)

        # Step 1: Scrape HTML from website
        scraper = Scraper(config)
        raw_html = scraper.scrape()

        if not raw_html:
            logger.warning("No HTML content returned")
            return

        # Step 2: Parse HTML to extract records
        parser = Parser()
        parsed_data = parser.parse(raw_html)

        items = parsed_data.get('items', [])
        if not items:
            logger.warning("No records found")
            return

        logger.info(f"Parsed {len(items)} records")

        # Step 3: Serialize data to standard format
        serializer = Serializer()
        output_data = serializer.serialize(parsed_data)

        # Save JSON output in project directory
        output_json = Path(__file__).parent / 'output.json'
        with open(output_json, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)
        logger.info(f"JSON saved to {output_json}")

        # Generate timestamp for output files
        timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')

        # Save timestamped JSON
        json_file = data_dir / f"richland_{timestamp}.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)

        # Save CSV (only if data is available)
        csv_file = data_dir / f"richland_{timestamp}.csv"
        csv_data = serializer.to_csv_format(items)

        if csv_data:
            with open(csv_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=csv_data[0].keys())
                writer.writeheader()
                writer.writerows(csv_data)
            csv_status = f"CSV:  {csv_file}"
        else:
            logger.warning("No CSV data generated")
            csv_status = "CSV:  Not created (no data)"

        # Summary logging
        logger.info("=" * 60)
        logger.info(f"Complete! {len(items)} records scraped")
        logger.info(f"JSON: {json_file}")
        logger.info(csv_status)
        logger.info("=" * 60)

    except FileNotFoundError as e:
        logger.error(f"Configuration file not found: {e}", exc_info=True)
        raise
    except yaml.YAMLError as e:
        logger.error(f"Error parsing configuration file: {e}", exc_info=True)
        raise
    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        raise


if __name__ == "__main__":
    main()