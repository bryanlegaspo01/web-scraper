import yaml
import json
import os
from .scraper import CalhounScraper
from .parser import CalhounParser
from .serializer import CalhounSerializer

def run():
    # Get path relative to this file
    base_dir = os.path.dirname(__file__)
    config_path = os.path.join(base_dir, "config.yaml")
    output_path = os.path.join(base_dir, "calhoun_output.json")

    # Load config
    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    # Initialize scraper, parser, serializer
    scraper = CalhounScraper(config, None)
    parser = CalhounParser()
    serializer = CalhounSerializer()

    # Scrape and parse
    html = scraper.scrape()
    records = parser.parse(html)

    # Serialize and save
    output = serializer.serialize(records)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)

    print(f"Saved {len(output)} records to {output_path}")

if __name__ == "__main__":
    run()
