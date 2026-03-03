from pathlib import Path
import yaml
from .scraper import MarionScraper


def main():
    base = Path(__file__).parent
    config_path = base / "config.yaml"

    try:
        with open(config_path) as f:
            config = yaml.safe_load(f)
    except FileNotFoundError:
        print(f"Error: Config file not found at {config_path}")
        return 1
    except yaml.YAMLError as e:
        print(f"Error: Invalid YAML in config: {e}")
        return 1

    try:
        scraper = MarionScraper(config)
        scraper.run()
    except Exception as e:
        print(f"Scraper failed: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    main()
