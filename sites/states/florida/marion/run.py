from pathlib import Path

import yaml

from sites.states.florida.marion.scraper import Scraper


def load_config():
    config_path = Path(__file__).parent / "config.yaml"
    with open(config_path) as f:
        raw_config = yaml.safe_load(f)

    # Merge site + webdriver configs
    return raw_config["site"] | raw_config.get("webdriver", {})


def main():
    config = load_config()
    scraper = Scraper(config)
    try:
        records = scraper.scrape()
        print(f"Scraping completed: {len(records)} records enriched.")
    except Exception as e:
        print(f"Scraping failed: {e}")
        raise SystemExit(1) from e


if __name__ == "__main__":
    main()
