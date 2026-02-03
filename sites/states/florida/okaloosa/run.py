"""Standalone runner for Okaloosa County scraper"""

import json
import csv
import logging
from pathlib import Path
from datetime import datetime
import sys

# Handle imports whether run directly or via CLI
try:
    from .scraper import Scraper
    from .parser import Parser
    from .serializer import Serializer
except ImportError:
    from scraper import Scraper
    from parser import Parser
    from serializer import Serializer


def setup_logging():
    """Configure logging"""
    log_dir = Path(__file__).parent.parent.parent.parent / 'logs' / 'florida' / 'okaloosa'
    log_dir.mkdir(parents=True, exist_ok=True)
    
    log_file = log_dir / f"{datetime.now().strftime('%Y-%m-%d')}.log"
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler()
        ]
    )
    
    return logging.getLogger(__name__)


def save_results(data, output_dir):
    """Save results in multiple formats"""
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
    
    # Save as JSON
    json_file = output_dir / f"okaloosa_{timestamp}.json"
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"✓ Saved JSON: {json_file}")
    
    # Save as CSV (flat format)
    if data.get('records'):
        serializer = Serializer()
        csv_data = serializer.to_csv_format(data['records'])
        
        csv_file = output_dir / f"okaloosa_{timestamp}.csv"
        if csv_data:
            keys = csv_data[0].keys()
            with open(csv_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=keys)
                writer.writeheader()
                writer.writerows(csv_data)
            print(f"✓ Saved CSV: {csv_file}")
    
    return json_file


def main():
    """Main execution function"""
    logger = setup_logging()
    logger.info("=" * 80)
    logger.info("Starting Okaloosa County, Florida surplus funds scraper")
    logger.info("=" * 80)
    
    # Setup paths - find project root
    current_dir = Path(__file__).parent
    # Go up: okaloosa -> florida -> states -> site -> project_root
    project_root = current_dir.parent.parent.parent.parent
    data_dir = project_root / 'data' / 'florida' / 'okaloosa'
    
    try:
        # Step 1: Scrape
        logger.info("Step 1: Initializing scraper...")
        scraper = Scraper()
        
        logger.info("Step 2: Scraping data...")
        raw_data = scraper.scrape()
        logger.info(f"Scraped {len(raw_data)} raw records")
        
        if not raw_data:
            logger.warning("No data scraped. Check the website or selectors.")
            return
        
        # Step 3: Parse
        logger.info("Step 3: Parsing and normalizing data...")
        parser = Parser()
        parsed_data = parser.parse(raw_data)
        logger.info(f"Parsed {len(parsed_data)} records")
        
        # Step 4: Serialize
        logger.info("Step 4: Serializing for output...")
        serializer = Serializer()
        output_data = serializer.serialize(parsed_data)
        
        # Step 5: Save
        logger.info("Step 5: Saving results...")
        output_file = save_results(output_data, data_dir)
        
        # Summary
        logger.info("=" * 80)
        logger.info("SCRAPING COMPLETE!")
        logger.info(f"Total records: {len(parsed_data)}")
        logger.info(f"Output file: {output_file}")
        logger.info("=" * 80)
        
        # Print sample record for standup demo
        if parsed_data:
            print("\n" + "=" * 80)
            print("SAMPLE RECORD (for demo):")
            print("=" * 80)
            sample = parsed_data[0]
            print(f"Parcel ID: {sample.get('parcel_id')}")
            print(f"Owner: {sample.get('owner_name')}")
            print(f"Property: {sample.get('property_address')}")
            print(f"Surplus Amount: ${sample.get('surplus_amount', 0):,.2f}")
            print(f"Source: {sample.get('source_url')}")
            print("=" * 80)
        
        scraper.close()
        
    except Exception as e:
        logger.error(f"Error during scraping: {e}", exc_info=True)
        raise


if __name__ == "__main__":
    main()