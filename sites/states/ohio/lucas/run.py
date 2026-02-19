"""
Integrated Lucas County Scraper
Combines PDF scraping + property data enrichment
"""
import yaml
import json
from pathlib import Path
from datetime import datetime, timezone

from core.logger import get_logger

# Import PDF scraper components (existing)
from .parser import LucasParser
from .serializer import LucasSerializer
from .pdf_run import _download_file, _extract_text_from_pdf_path
from .scraper import LucasScraper

# Import enrichment scraper (new)
from .enrichment_scraper import LucasPropertyEnricher


def run_integrated_scraper(config_path=None, enable_enrichment=True):
    """
    Run complete Lucas County scraper:
    1. Download PDF
    2. Extract text with OCR
    3. Parse excess funds notices
    4. Enrich with property data (optional)
    
    Args:
        config_path: Path to config.yaml (default: ./config.yaml)
        enable_enrichment: Whether to enrich with property data (default: True)
    """
    base_path = Path(__file__).parent
    config_path = config_path or (base_path / 'config.yaml')
    
    logger = get_logger('ohio.lucas.integrated')
    logger.info('=' * 60)
    logger.info('Lucas County Integrated Scraper')
    logger.info('=' * 60)
    
    # Load config
    with open(config_path) as f:
        config = yaml.safe_load(f)
    
    # === STEP 1: PDF SCRAPING ===
    logger.info("STEP 1: PDF Scraping")
    logger.info("-" * 60)
    
    try:
        output_dir = Path(config['output']['data_dir'])
        output_dir.mkdir(parents=True, exist_ok=True)
        
        raw_dir = output_dir / 'raw'
        raw_dir.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now(timezone.utc).strftime('%Y-%m-%d')
        pdf_path = raw_dir / f'{timestamp}.pdf'
        
        # Download PDF
        if pdf_path.exists():
            logger.info(f'PDF already exists: {pdf_path}')
        else:
            # Dynamically resolve the actual PDF URL from the newsflash page
            logger.info(f'Resolving PDF URL from newsflash page...')
            scraper = LucasScraper(config, logger)
            url = scraper.get_latest_pdf_url()
            logger.info(f'PDF URL: {url}')
            
            logger.info(f'Downloading PDF...')
            _download_file(url, pdf_path, logger)
        
        # Extract text
        logger.info('Extracting text from PDF...')
        pdf_text = _extract_text_from_pdf_path(pdf_path, logger)
        
        # Save raw text
        raw_text_path = raw_dir / f'{timestamp}_raw_text.txt'
        with open(raw_text_path, 'w', encoding='utf-8') as f:
            f.write(pdf_text)
        logger.info(f'Raw text saved: {raw_text_path}')
        
        # Parse
        logger.info('Parsing excess funds notices...')
        parser = LucasParser()
        parsed_data = parser.parse(pdf_text)
        logger.info(f"Parsed {len(parsed_data.get('items', []))} items")
        
        # Serialize
        serializer = LucasSerializer()
        final_data = serializer.serialize(parsed_data)
        
        # Save base output
        base_output = output_dir / f'{timestamp}.json'
        with open(base_output, 'w', encoding='utf-8') as f:
            json.dump(final_data, f, indent=2, ensure_ascii=False)
        logger.info(f'Base data saved: {base_output}')
        
    except Exception as e:
        logger.exception('Error during PDF scraping')
        raise
    
    # === STEP 2: PROPERTY ENRICHMENT ===
    if enable_enrichment:
        logger.info("")
        logger.info("STEP 2: Property Data Enrichment")
        logger.info("-" * 60)
        
        try:
            enricher = LucasPropertyEnricher(logger=logger)
            enricher.start()
            try:
                enriched_records = enricher.enrich_records(final_data['items'])
            finally:
                enricher.stop()

            final_data['items'] = enriched_records
            final_data['enrichment'] = {
                'enriched_at': datetime.now(timezone.utc).isoformat(),
                'source': 'https://icare.co.lucas.oh.us/LucasCare/search/commonsearch.aspx',
                'fields_added': ['parcel_number', 'sale_amount', 'sale_date']
            }

            enriched_output = output_dir / f'{timestamp}_enriched.json'
            with open(enriched_output, 'w', encoding='utf-8') as f:
                json.dump(final_data, f, indent=2, ensure_ascii=False)
            logger.info(f'Enriched data saved: {enriched_output}')

        except Exception as e:
            logger.exception('Error during enrichment')
            logger.warning('Continuing without enrichment...')
    
    logger.info('=' * 60)
    logger.info('Scraping Complete!')
    logger.info('=' * 60)


if __name__ == '__main__':
    import sys
    
    # Allow running with or without enrichment
    enable_enrichment = '--no-enrichment' not in sys.argv
    
    run_integrated_scraper(enable_enrichment=enable_enrichment)