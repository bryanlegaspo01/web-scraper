"""Standalone runner for Montgomery County, Alabama"""
import yaml
import json
from datetime import datetime # Added for unique filenames
from pathlib import Path
from core.browser import create_driver
from core.logger import get_logger
from .scraper import MontgomeryALScraper
from .parser import MontgomeryALParser
from .serializer import MontgomeryALSerializer

def main():
    base_path = Path(__file__).parent
    # project_root points to the main 'surplus-scraper' directory
    project_root = base_path.parents[3] 
    
    with open(base_path / 'config.yaml') as f:
        config = yaml.safe_load(f)

    logger = get_logger('alabama.montgomery')
    logger.info("Starting Montgomery County Scraper...")

    driver = create_driver(config)
    try:
        scraper = MontgomeryALScraper(config, driver)
        pdf_url = scraper.scrape() 

        if pdf_url:
            parser = MontgomeryALParser()
            parsed_data = parser.parse(pdf_url)

            serializer = MontgomeryALSerializer()
            final_data = serializer.serialize(parsed_data)
            
            # --- UNIQUE FILENAME LOGIC ---
            output_dir = project_root / "data" / "processed"
            output_dir.mkdir(parents=True, exist_ok=True) 
            
            # Generates a string like '20260205_123045'
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"montgomery_surplus_{timestamp}.json"
            output_path = output_dir / filename
            
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(final_data, f, indent=4) 
                
            logger.info(f"Successfully scraped {len(final_data)} items.")
            logger.info(f"New data file created: {output_path}")
        else:
            logger.warning("No URL retrieved. Check scraper logic.")

    except Exception:
        import traceback
        logger.error("Detailed Traceback:")
        logger.error(traceback.format_exc()) 
    finally:
        driver.quit() 

if __name__ == '__main__':
    main()