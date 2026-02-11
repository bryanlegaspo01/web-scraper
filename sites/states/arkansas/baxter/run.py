from .scraper import BaxterScraper
from pathlib import Path

def main():
    config_file = Path(__file__).parent / "config.yaml"
    scraper = BaxterScraper(str(config_file))
    scraper.scrape()

if __name__ == "__main__":
    main()
