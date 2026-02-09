import os
import sys
import json
import logging
from pathlib import Path
from datetime import datetime
import yaml

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent.parent))

from core.browser import create_driver
from core.logger import get_logger
from sites.states.arizona.yuma.scraper import Scraper
from sites.states.arizona.yuma.parser import Parser
from sites.states.arizona.yuma.serializer import Serializer


def main():
    # Load config
    config_path = Path(__file__).parent / 'config.yaml'
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    
    # Setup logger
    logger = get_logger('arizona.yuma')
    logger.info("Starting Yuma County scrape")
    
    driver = None
    try:
        # Create Selenium driver (pass scraping config which contains headless setting)
        driver = create_driver(config['scraping'])
        
        # Execute pipeline
        scraper = Scraper(config, driver)
        scraped_data = scraper.scrape()
        logger.info("Scrape complete, starting parser")
        
        parser = Parser()
        parsed_data = parser.parse(scraped_data)
        logger.info(f"Parsed {len(parsed_data['items'])} total items")
        
        serializer = Serializer()
        serialized_data = serializer.serialize(parsed_data)
        logger.info(f"Serialized {len(serialized_data['items'])} valid items")
        
        # Save output
        try:
            print(f"[RUN] About to save output...")
            os.makedirs(config['output']['data_dir'], exist_ok=True)
            output_file = os.path.join(
                config['output']['data_dir'],
                f"{datetime.now().strftime('%Y-%m-%d')}.json"
            )
            
            print(f"[RUN] Opening file: {output_file}")
            with open(output_file, 'w') as f:
                print(f"[RUN] Writing JSON...")
                json.dump(serialized_data, f, indent=2)
            
            print(f"[RUN] File written successfully")
            logger.info(f"Output saved to {output_file}")
            logger.info(f"Total records: {len(serialized_data['items'])}")
        except Exception as e:
            print(f"[ERROR] Failed to save output: {e}")
            print(f"[ERROR] Type: {type(e)}")
            import traceback
            print(f"[ERROR] Traceback:\n{traceback.format_exc()}")
            logger.error(f"Failed to save output: {e}")
            raise
    
    except Exception as e:
        print(f"[FATAL] Error in main: {e}")
        print(f"[FATAL] Type: {type(e)}")
        import traceback
        print(f"[FATAL] Traceback:\n{traceback.format_exc()}")
        logger.error(f"Pipeline failed: {e}")
        raise
    
    finally:
        if driver:
            driver.quit()
            logger.info("Browser closed")


if __name__ == '__main__':
    main()
