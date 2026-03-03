import csv
import json
import yaml
from datetime import datetime
from pathlib import Path

from core.browser import create_driver
from core.logger import get_logger

from .parser import CitrusParser
from .scraper import CitrusScraper
from .serializer import CitrusSerializer


def main():
    """Run Citrus County scraper independently."""
    base_path = Path(__file__).parent

    with open(base_path / "config.yaml") as f:
        config = yaml.safe_load(f)

    logger = get_logger("florida.citrus")
    logger.info("Starting Citrus County scraper")

    data_dir = Path(config["output"]["data_dir"])
    data_dir.mkdir(parents=True, exist_ok=True)

    driver = create_driver(config)
    try:
        # Scrape – returns list of detail dicts
        scraper = CitrusScraper(config, driver)
        raw_records = scraper.scrape()

        # Parse / clean
        parser = CitrusParser()
        parsed_data = parser.parse(raw_records)
        parsed_data["metadata"]["scrape_date"] = datetime.now().isoformat()

        # Serialize to final schema
        serializer = CitrusSerializer()
        final_data = serializer.serialize(parsed_data)

        timestamp = datetime.now().strftime("%Y-%m-%d")

        # Save JSON
        json_file = data_dir / f"{timestamp}.json"
        with open(json_file, "w") as f:
            json.dump(final_data, f, indent=2)
        logger.info(f"JSON saved → {json_file}")

        # Save CSV
        csv_file = data_dir / f"{timestamp}.csv"
        save_to_csv(final_data, csv_file)
        logger.info(f"CSV  saved → {csv_file}")

        logger.info(f"Total records: {len(final_data.get('items', []))}")

    except Exception as exc:
        logger.error(f"Scraper failed: {exc}")
        raise
    finally:
        driver.quit()


def save_to_csv(data, filepath):
    fieldnames = [
        "county",
        "state",
        "source",
        "case_number",
        "parcel_id",
        "legal_description",
        "applicant_names",
        "property_owners",
        "property_address",
        "surplus",
        "sale_price",
    ]

    items = data.get("items", [])

    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for item in items:
            writer.writerow({k: item.get(k, "") for k in fieldnames})


if __name__ == "__main__":
    main()
