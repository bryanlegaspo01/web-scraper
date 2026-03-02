from pathlib import Path
import yaml
import csv
import re
import asyncio


from .scraper import scrape_property, get_browser, run_scraper
from .serializer import Serializer
from core.logger import get_logger

logger = get_logger("columbia_main")

CONFIG_PATH = Path(__file__).parent / "config.yaml"
CSV_FILE = "data/florida/columbia/columbia_fl_unclaimed_tax_deed_funds.csv"


async def enrich_csv_with_sales():
    """Enrich CSV file with sales price, amount owed, and status for each parcel."""
    updated_rows = []

    with open(CSV_FILE, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    playwright, browser, page = await get_browser()

    for i, row in enumerate(rows):
        parcel_raw = row.get("Parcel ID", "").strip()
        parcel_id = parcel_raw.replace("-", "")

        # Skip header or empty rows
        if parcel_id.upper() == "PARCEL ID" or not parcel_id:
            continue

        owner_full = row.get("Owner Name / Address", "")
        owner_name = owner_full.split("\n")[0].strip()

        # Convert unclaimed amount safely
        try:
            raw_amount = row.get("Unclaimed Amount", "0")
            raw_amount = re.sub(r"[^0-9.]", "", str(raw_amount))
            unclaimed_amount = float(raw_amount) if raw_amount else 0.0
        except Exception:
            unclaimed_amount = 0.0

        try:
            sales_price, amount_owed, status = await scrape_property(
                page, parcel_id, owner_name, unclaimed_amount
            )

            row["Sales Price"] = sales_price
            row["Amount Owed"] = amount_owed
            row["Status"] = status

            logger.info("Parcel %s → %s → Sales=%s", parcel_id, status, sales_price)

        except Exception:
            logger.exception("Parcel error %s", parcel_id)
            row["Sales Price"] = None
            row["Amount Owed"] = None
            row["Status"] = "ERROR"

        updated_rows.append(row)

        # Incremental save (safe)
        with open(CSV_FILE, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=updated_rows[0].keys())
            writer.writeheader()
            writer.writerows(updated_rows)

        logger.info("Saved %d/%d rows", i + 1, len(rows))

    await browser.close()
    await playwright.stop()
    logger.info("CSV enrichment finished")


def run_full_scraper():
    """Run both the original scraper and the Playwright enrichment."""
    # Load config
    try:
        with open(CONFIG_PATH) as f:
            config = yaml.safe_load(f)
    except FileNotFoundError:
        logger.exception("Config file not found: %s", CONFIG_PATH)
        return
    except yaml.YAMLError:
        logger.exception("Invalid YAML in config")
        return

    logger.info("Starting Columbia scraper (YAML)...")
    records = run_scraper(config)

    if not records:
        logger.warning("No records found. Exiting.")
        return

    output_path = config.get("output_path", "output")
    Serializer.save_csv(
        records, output_path, "columbia_fl_unclaimed_tax_deed_funds.csv"
    )
    Serializer.save_json(
        records, output_path, "columbia_fl_unclaimed_tax_deed_funds.jsonl"
    )

    logger.info(
        "Scraper finished successfully. Scraped %d records. Saved to %s",
        len(records),
        output_path,
    )

    # Run Playwright CSV enrichment
    logger.info("Starting Playwright CSV enrichment...")
    asyncio.run(enrich_csv_with_sales())
    logger.info("CSV enrichment completed.")


if __name__ == "__main__":
    run_full_scraper()
