import yaml
import json
from pathlib import Path
from sites.enrichment.true_people_search.scraper import DecodoTestScraper
from core.proxy.decodo import DecodoProxy

def main():
    # Load environment variables
    from dotenv import load_dotenv
    import os
    load_dotenv()

    base_path = Path(__file__).parent
    config_path = base_path / 'config.yaml'
    
    if not config_path.exists():
        print(f"Config file not found at {config_path}")
        return

    with open(config_path) as f:
        config = yaml.safe_load(f)
        
    print("Initializing Decodo Proxy...")
    # Proxy Integration Logic
    if config.get('proxy') and config['proxy'].get('provider') == 'decodo':
        # Inject credentials from env if missing or placeholders
        if config['proxy'].get('username') == '${DECODO_USERNAME}':
            config['proxy']['username'] = os.getenv('DECODO_USERNAME')
        if config['proxy'].get('password') == '${DECODO_PASSWORD}':
            config['proxy']['password'] = os.getenv('DECODO_PASSWORD')

        proxy_helper = DecodoProxy(config['proxy'])
        
        # Determine engine to format proxy correctly
        engine = config.get('browser', {}).get('engine', 'selenium').lower()
        
        if engine == 'playwright':
            proxy_config = proxy_helper.get_playwright_proxy()
            if proxy_config:
                config['browser']['proxy'] = proxy_config
                print(f"Configured Playwright proxy: {proxy_config['server']}")
        else:
             print("Warning: Proxy configuration is only supported for Playwright engine")
    
    print("Starting Scraper...")
    scraper = DecodoTestScraper(config)
    result = scraper.scrape()
    
    print("\n--- Scrape Result ---")
    # Truncate output for readability if list is long
    print(json.dumps(result, indent=2))
    
    # Save output
    output_config = config.get('output', {})
    output_dir = Path(output_config.get('data_dir', 'data/output'))
    output_dir.mkdir(parents=True, exist_ok=True)
    
    with open(output_dir / 'result.json', 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2)
        
    if 'results' in result and len(result['results']) > 0:
        print(f"\nSUCCESS: Found {len(result['results'])} records.")
    else:
        print("\nNote: No specific records found, check logs for details.")

if __name__ == "__main__":
    main()
