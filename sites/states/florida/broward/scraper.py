from playwright.sync_api import sync_playwright
from core.base.scraper import BaseScraper
from .selectors import Selectors
import logging

logger = logging.getLogger(__name__)


class Scraper(BaseScraper):
    def __init__(self, config, driver=None):
        self.config = config
        self.url = config["site"]["url"]

    def scrape(self):
        """
        Scrapes all pages of the Broward County deed auction results.
        Returns a list of HTML strings (one per page's table).
        """
        all_tables = []

        with sync_playwright() as p:
            # Launch browser
            headless = self.config.get("headless", True)
            browser = p.chromium.launch(headless=headless)
            context = browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
            )
            page = context.new_page()

            logger.info(f"Navigating to {self.url}")
            page.goto(self.url)

            # Wait for initial table load
            try:
                page.wait_for_selector(Selectors.RESULTS_TABLE, timeout=10000)
            except Exception:
                logger.error("Table not found on initial load")
                browser.close()
                return []

            page_num = 1
            while True:
                logger.info(f"Scraping page {page_num}")

                # Extract current table HTML
                try:
                    table_html = page.locator(Selectors.RESULTS_TABLE).evaluate(
                        "el => el.outerHTML"
                    )
                    all_tables.append(table_html)
                except Exception as e:
                    logger.error(f"Error extracting table on page {page_num}: {e}")
                    break

                # Check for Next button
                next_btn = page.locator(Selectors.NEXT_BUTTON).first

                # Check if button exists and is visible
                if not next_btn.is_visible():
                    logger.info("Next button not visible. Reached end of results.")
                    break

                # Check if it's disabled (sometimes "Next" becomes text or has a disabled class)
                # In the HTML we saw, enabled is an <a> tag. If disabled, it might be a <span> or have a class.
                # We can try to click. If it fails or doesn't trigger navigation, we handle it.

                try:
                    # Click and wait for the AJAX request to complete
                    with page.expect_response(
                        lambda response: (
                            "table/filter" in response.url and response.status == 200
                        ),
                        timeout=5000,
                    ) as _:
                        next_btn.click()

                    # Wait a small buffer for DOM update after response
                    page.wait_for_timeout(1000)
                    page_num += 1

                except Exception as e:
                    logger.info(f"Pagination stopped: {e}")
                    # If timeout waiting for response, it likely means no request was sent (last page?)
                    break

            browser.close()

        return all_tables
