from pathlib import Path
import yaml
import json
from datetime import datetime
from .scraper import Scraper
from .parser import Parser

def main():
    # Load config
    base_path = Path(__file__).parent
    with open(base_path / 'config.yaml') as f:
        config = yaml.safe_load(f)
    
    # Initialize and run scraper
    scraper = Scraper(config)
    print(f"Starting scrape for {config['site']['name']}...")
    raw_html_pages = scraper.scrape()
    print(f"Scraped {len(raw_html_pages)} pages.")
    
    # Parse results
    parser = Parser()
    data = parser.parse(raw_html_pages)
    print(f"Parsed {len(data)} records.")
    
    # Determine output directory
    if 'output' in config and 'data_dir' in config['output']:
        # data_dir is relative to project root, so we need to find project root
        # Assuming run.py is in sites/states/florida/broward/, root is 4 levels up
        project_root = base_path.parent.parent.parent.parent
        data_dir = project_root / config['output']['data_dir']
    else:
        data_dir = base_path / 'data'
        
    data_dir.mkdir(parents=True, exist_ok=True)
    
    # Save with timestamp
    timestamp = datetime.now().strftime('%Y-%m-%d')
    output_file = data_dir / f"{timestamp}.json"
    
    with open(output_file, 'w') as f:
        json.dump(data, f, indent=2)
    print(f"Results saved to {output_file}")
    
    # Print sample
    if data:
        print("\nSample Record:")
        print(json.dumps(data[0], indent=2))

if __name__ == '__main__':
    main()
