import random
import time
import yaml
import os
from core.base.scraper import BaseScraper
from core.browser import create_driver
from core.logger import get_logger

from sites.states.florida.calhoun.parser import CalhounParser
from sites.states.florida.calhoun.serializer import CalhounSerializer
from sites.states.florida.calhoun import selectors

logger = get_logger(__name__, log_file="logs/calhoun.log")


class CalhounScraper(BaseScraper):
    def __init__(self, config_path="sites/states/florida/calhoun/config.yaml"):
        if not os.path.exists(config_path):
            raise FileNotFoundError(f"Config not found at {config_path}")
        with open(config_path, "r") as f:
            self.county_config = yaml.safe_load(f)

        # We use the standard driver but we will spawn new pages from its browser instance
        browser_config = {
            "engine": "playwright",
            "headless": False,
            "args": ["--disable-blink-features=AutomationControlled"],
        }
        self.driver = create_driver(browser_config)
        super().__init__(browser_config, self.driver)

    def scrape(self):
        results = []
        browser_instance = self.driver._browser  # Access the raw playwright browser

        # Start with the Clerk List
        main_page = self.driver._page
        try:
            logger.info(f"Opening Clerk page: {self.county_config['base_url']}")
            main_page.goto(self.county_config["base_url"], wait_until="networkidle")
            main_page.wait_for_selector(selectors.CARD_CONTAINER)

            card_locators = main_page.locator(selectors.CARD_CONTAINER)
            count = card_locators.count()
            logger.info(f"Found {count} records. Extracting links...")

            # Pre-collect data from the main list
            jobs = []
            for i in range(count):
                card = card_locators.nth(i)
                link_el = card.locator(selectors.APPRAISER_LINK)
                jobs.append(
                    {
                        "data": CalhounParser.parse_clerk_card(card.inner_html()),
                        "url": link_el.get_attribute("href")
                        if link_el.count() > 0
                        else None,
                    }
                )

            # Process each link in a NEW PAGE (The "Old Code" Trick)
            for i, job in enumerate(jobs):
                data = job["data"]
                if job["url"]:
                    logger.info(f"[{i + 1}/{count}] Opening Fresh Tab for Beacon...")

                    # Create a completely isolated page for this specific parcel
                    detail_page = browser_instance.new_page()

                    # Apply stealth to this specific page
                    detail_page.add_init_script("delete navigator.__proto__.webdriver")

                    try:
                        detail_page.goto(job["url"], wait_until="domcontentloaded")

                        # ⚠️ MANUAL STEP: Click "Agree" in this new tab if it's the first time
                        # The wait is long enough for you to interact
                        detail_page.wait_for_selector(
                            selectors.BEACON_SUMMARY, timeout=25000
                        )

                        beacon_html = detail_page.content()
                        extra_data = CalhounParser.parse_beacon_summary(beacon_html)
                        data.update(extra_data)
                    except Exception as e:
                        logger.warning(f"Card {i + 1} failed in fresh tab: {e}")
                    finally:
                        detail_page.close()  # Close tab to clear fingerprint traces

                results.append(data)
                # Sleep to mimic "reading time"
                time.sleep(random.uniform(3, 6))

            output_path = self.county_config["output_path"]
            CalhounSerializer.save_json(results, output_path)
            logger.info(f"Successfully saved to {output_path}")

        except Exception as e:
            logger.error(f"Scrape failed: {e}")
        finally:
            self.driver.quit()


def main():
    scraper = CalhounScraper()
    scraper.scrape()


if __name__ == "__main__":
    main()
