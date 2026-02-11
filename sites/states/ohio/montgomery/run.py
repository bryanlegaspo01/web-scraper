import yaml
import json
import csv
from pathlib import Path
from datetime import datetime
from core.logger import get_logger
from .scraper import MontgomeryScraper
from .parser import MontgomeryParser
from .serializer import MontgomerySerializer


def main():
    base_path = Path(__file__).parent
    with open(base_path / 'config.yaml') as f:
        config = yaml.safe_load(f)

    logger = get_logger('ohio.montgomery')
    logger.info("Starting Montgomery County (OH) scraper")

    try:
        scraper = MontgomeryScraper(config)
        pdf_text = scraper.scrape()
        logger.info("PDF downloaded and extracted")

        parser = MontgomeryParser()
        parsed_data = parser.parse(pdf_text)

        serializer = MontgomerySerializer()
        final_data = serializer.serialize(parsed_data)

        output_dir = Path(config['output']['data_dir'])
        output_dir.mkdir(parents=True, exist_ok=True)

        today = datetime.now().strftime('%Y-%m-%d')

        # Save JSON
        json_file = output_dir / f'{today}.json'
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(final_data, f, indent=2, ensure_ascii=False)

        logger.info(f"JSON saved to {json_file}")

        # Save CSV
        csv_file = output_dir / f'{today}.csv'
        if final_data['items']:
            with open(csv_file, 'w', newline='', encoding='utf-8') as f:
                fieldnames = final_data['items'][0].keys()
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(final_data['items'])

            logger.info(f"CSV saved to {csv_file}")

        logger.info(f"Total records: {len(final_data['items'])}")
        return final_data

    except Exception as e:
        logger.error(f"Error: {str(e)}")
        raise


if __name__ == "__main__":
    main()