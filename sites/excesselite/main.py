import logging
import os

from scrapers.mortgageLeadScraper import run_playwright_scraper

# -----------------------------
# Ensure folders exist
# -----------------------------
os.makedirs("output", exist_ok=True)
os.makedirs("reports", exist_ok=True)

# -----------------------------
# Configure logging
# -----------------------------
logging.basicConfig(
    filename="scraper.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

# -----------------------------
# Main Runner
# -----------------------------

def main():
    logging.info("Playwright Mortgage Scraper started")

    try:
        run_playwright_scraper()
        logging.info("Playwright Mortgage Scraper completed successfully")
        print("Playwright Mortgage Scraper finished successfully!")

    except Exception as e:
        logging.error(f"Playwright Scraper error: {e}", exc_info=True)
        print("An error occurred. Check scraper.log for details.")

    finally:
        logging.info("Playwright Mortgage Scraper finished")

# -----------------------------
# Entry Point
# -----------------------------

if __name__ == "__main__":
    main()
