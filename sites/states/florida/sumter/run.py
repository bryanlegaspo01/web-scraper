from pathlib import Path
import yaml

from .scraper import SumterScraper
from .serializer import save_csv, save_json
from core.logger import get_logger   


logger = get_logger("sumter_run", log_file="logs/sumter_run.log")


def main():
    try:
        logger.info("Starting Sumter County scraper")

        base_dir = Path(__file__).resolve().parent
        config_path = base_dir / "config.yaml"

        logger.info(f"Loading config from {config_path}")

        with open(config_path, "r") as f:
            config = yaml.safe_load(f)

        logger.info("Config loaded successfully")

        scraper = SumterScraper(config)
        logger.info("Scraper initialized")

        data = scraper.run()
        logger.info(f"Scraper finished. Records found: {len(data)}")

        save_csv(data, config["output"]["csv_path"])
        logger.info("CSV file saved")

        save_json(data, config["output"]["json_path"])
        logger.info("JSON file saved")

        print(f"Saved {len(data)} records")
        logger.info("Run completed successfully")

    except Exception as e:
        logger.exception("Scraper failed with error")
        raise


if __name__ == "__main__":
    main()
