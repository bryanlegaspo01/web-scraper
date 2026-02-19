import yaml
import json
import csv
from pathlib import Path
from datetime import datetime
from core.logger import get_logger
from .scraper import CollierScraper
from .parser import CollierParser
from .serializer import CollierSerializer


def main():
    # Load configuration
    base_path = Path(__file__).parent
    with open(base_path / 'config.yaml') as f:
        config = yaml.safe_load(f)
    
    # Initialize logger
    logger = get_logger('florida.collier')
    logger.info("Starting Collier County PDF scraper")
    
    try:
        # Scrape the PDF
        scraper = CollierScraper(config)
        pdf_text = scraper.scrape()
        logger.info("PDF downloaded and text extracted successfully")
        
        # Parse the PDF text
        parser = CollierParser()
        parsed_data = parser.parse(pdf_text)
        
        # Serialize for backend
        serializer = CollierSerializer()
        final_data = serializer.serialize(parsed_data)
        
        logger.info(f"Scraped {len(final_data.get('items', []))} records from Collier County")
        
        # Save to file
        output_dir = Path(config['output']['data_dir'])
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Create filename with today's date
        today = datetime.now().strftime('%Y-%m-%d')
        output_file = output_dir / f'{today}.json'
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(final_data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Data saved to {output_file}")
        
        # Save as CSV
        csv_file = output_dir / f'{today}.csv'
        if final_data.get('items'):
            with open(csv_file, 'w', newline='', encoding='utf-8') as f:
                # Get field names from the first item
                fieldnames = list(final_data['items'][0].keys())
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                
                writer.writeheader()
                writer.writerows(final_data['items'])
            
            logger.info(f"CSV data saved to {csv_file}")
        
        return final_data
        
    except Exception as e:
        logger.error(f"Error scraping Collier County: {str(e)}")
        raise


if __name__ == "__main__":
    main()