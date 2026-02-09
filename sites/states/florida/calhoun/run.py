import yaml
import json
import os
from pathlib import Path
from .scraper import CalhounScraper
from .parser import CalhounParser
from .serializer import CalhounSerializer

def run():

    current_dir = Path(__file__).resolve().parent
    
    project_root = current_dir.parents[3] 
    output_dir = project_root / "data" / "florida" / "calhoun"
    
    output_dir.mkdir(parents=True, exist_ok=True)
    
    config_path = current_dir / "config.yaml"
    output_path = output_dir / "calhoun_output.json"

    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    scraper = CalhounScraper(config, None)
    parser = CalhounParser()
    serializer = CalhounSerializer()

    html = scraper.scrape()
    records = parser.parse(html)

    output = serializer.serialize(records)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)

    print(f"Saved {len(output)} records to {output_path}")

if __name__ == "__main__":
    run()