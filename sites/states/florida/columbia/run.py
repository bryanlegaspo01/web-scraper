from pathlib import Path
import yaml
from .scraper import run_scraper
from .serializer import Serializer
from core.logger import get_logger

logger = get_logger("columbia_main")


CONFIG_PATH = Path(__file__).parent / "config.yaml"


def main():
    try:
        with open(CONFIG_PATH) as f:
            config = yaml.safe_load(f)
    except FileNotFoundError:
        logger.exception("Config file not found: %s", CONFIG_PATH)
        return
    except yaml.YAMLError:
        logger.exception("Invalid YAML in config")
        return
    logger.info("Starting Columbia scraper...")

    records = run_scraper(config)

    if not records:
        logger.warning("No records found. Exiting.")
        return

    output_path = config.get("output_path", "output")
    Serializer.save_csv(
        records, output_path, "columbia_fl_unclaimed_tax_deed_funds.csv"
    )
    Serializer.save_json(
        records, output_path, "columbia_fl_unclaimed_tax_deed_funds.json"
    )

    logger.info(
        "Scraper finished successfully. Scraped %d records. Saved to %s",
        len(records),
        output_path,
    )


if __name__ == "__main__":
    main()
