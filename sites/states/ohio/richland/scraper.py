"""Richland County scraper using Playwright for Cloudflare-protected qPublic site"""

import logging
import time
import subprocess
import socket
from pathlib import Path
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
from .selectors import Selectors


class Scraper:
    """Web scraper for Richland County property sales data"""

    # Constants for magic numbers
    BROWSER_STARTUP_WAIT = 3  # seconds to wait for browser to start
    NAVIGATION_WAIT = 2  # seconds to wait between page navigations
    DEFAULT_TIMEOUT = 30  # default timeout in seconds
    DEFAULT_PAGE_LOAD_WAIT = 10  # default wait after page load
    DEFAULT_CDP_PORT = 9222

    def __init__(self, config):
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.browser_process = None

    def _is_port_in_use(self, port):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            return s.connect_ex(("localhost", port)) == 0

    def _launch_edge_browser(self, port=DEFAULT_CDP_PORT):
        if self._is_port_in_use(port):
            self.logger.info(f"Browser already running on port {port}")
            return None

        edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
        user_data_dir = r"C:\selenium\EdgeProfile"

        Path(user_data_dir).mkdir(parents=True, exist_ok=True)

        # Launch Edge with remote debugging port for Playwright CDP connection
        cmd = [
            edge_path,
            f"--remote-debugging-port={port}",
            f"--user-data-dir={user_data_dir}",
        ]

        self.logger.info(f"Launching Edge browser on port {port}")
        process = subprocess.Popen(
            cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
        time.sleep(self.BROWSER_STARTUP_WAIT)

        return process

    def _scrape_month_data(self, page, timeout):
        all_html = []

        # Wait for table to load with proper error handling
        try:
            page.wait_for_selector(Selectors.TABLE, timeout=timeout)
            self.logger.info("Table found on page")
        except PlaywrightTimeoutError:
            self.logger.warning("Table selector not found. Trying fallback 'table'...")
            try:
                page.wait_for_selector("table", timeout=timeout)
            except PlaywrightTimeoutError as e:
                self.logger.error(f"Failed to find table on page: {e}")
                raise

        all_html.append(page.content())
        page_num = 1
        self.logger.info(f"Collected page {page_num}")

        # Paginate through all pages
        while True:
            next_btn = page.query_selector(Selectors.NEXT_PAGE)
            if not next_btn or not next_btn.is_visible():
                self.logger.debug("No more pages to scrape")
                break

            self.logger.info("Clicking next page...")
            next_btn.click()

            # Wait for table to be present after navigation
            try:
                page.wait_for_selector(Selectors.TABLE, timeout=timeout)
            except PlaywrightTimeoutError:
                try:
                    page.wait_for_selector("table", timeout=timeout)
                except PlaywrightTimeoutError as e:
                    self.logger.error(f"Failed to load next page: {e}")
                    # Break instead of raising to preserve already scraped data
                    break

            all_html.append(page.content())
            page_num += 1
            self.logger.info(f"Collected page {page_num}")

        self.logger.info(f"Collected {page_num} page(s) for this month")
        return all_html

    def _get_scrape_plan(self):
        months = [
            "January",
            "February",
            "March",
            "April",
            "May",
            "June",
            "July",
            "August",
            "September",
            "October",
            "November",
            "December",
        ]

        # Allow scrape plan to be configured
        scrape_plan = self.config.get("scraping", {}).get("scrape_plan")
        if scrape_plan:
            return scrape_plan

        # Default scrape plan
        return [("2024", months), ("2025", months), ("2026", ["January", "February"])]

    def scrape(self) -> str:
        """Main scraping function - scrapes sales data for configured time period

        Returns:
            Combined HTML string with PAGE_BREAK delimiters

        Raises:
            Exception: If scraping fails
        """
        url = self.config["site"]["url"]
        timeout = (
            self.config.get("scraping", {}).get("timeout", self.DEFAULT_TIMEOUT) * 1000
        )
        page_load_wait = self.config.get("scraping", {}).get(
            "page_load_wait", self.DEFAULT_PAGE_LOAD_WAIT
        )
        use_cdp = self.config.get("scraping", {}).get("use_cdp", False)
        cdp_url = self.config.get("scraping", {}).get(
            "cdp_url", f"http://localhost:{self.DEFAULT_CDP_PORT}"
        )

        scrape_plan = self._get_scrape_plan()
        all_html = []
        browser = None

        try:
            # Launch browser if using CDP mode
            if use_cdp:
                port = int(cdp_url.split(":")[-1])
                self.browser_process = self._launch_edge_browser(port)

            with sync_playwright() as p:
                # Connect to existing browser via CDP or launch new one
                if use_cdp:
                    browser = self._connect_cdp_browser(p, cdp_url)
                    contexts = browser.contexts
                    context = contexts[0] if contexts else browser.new_context()
                    pages = context.pages
                    page = pages[0] if pages else context.new_page()
                else:
                    browser, page = self._launch_new_browser(p, timeout)

                # Navigate to site and access Sales List
                sales_list_url = self._navigate_to_sales_list(page, url, timeout)

                # Loop through years and months to scrape
                all_html = self._scrape_all_months(
                    page, sales_list_url, scrape_plan, timeout, page_load_wait
                )

                self.logger.info(
                    f"Scraping complete. Total pages collected: {len(all_html)}"
                )

                if not use_cdp:
                    browser.close()
                else:
                    self.logger.info("Leaving browser open (CDP mode)")

        except Exception as e:
            self.logger.error(f"Scraping failed: {e}", exc_info=True)
            if browser and not use_cdp:
                try:
                    browser.close()
                except Exception:
                    pass
            raise

        # Combine all HTML pages with delimiter
        return "\n<!-- PAGE_BREAK -->\n".join(all_html)

    def _connect_cdp_browser(self, playwright, cdp_url):
        self.logger.info(f"Connecting to browser at {cdp_url}")
        try:
            browser = playwright.chromium.connect_over_cdp(cdp_url)
            self.logger.info("Successfully connected to browser")
            return browser
        except Exception as e:
            self.logger.error(f"Failed to connect to browser: {e}")
            raise

    def _launch_new_browser(self, playwright, timeout):
        headless = self.config.get("scraping", {}).get("headless", False)
        user_agent = self.config.get("headers", {}).get(
            "User-Agent",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        )

        self.logger.info("Launching new browser instance")
        browser = playwright.chromium.launch(headless=headless)
        context = browser.new_context(
            user_agent=user_agent,
            viewport={"width": 1920, "height": 1080},
            java_script_enabled=True,
        )
        page = context.new_page()
        page.set_default_timeout(timeout)

        return browser, page

    def _navigate_to_sales_list(self, page, url, timeout):
        self.logger.info(f"Navigating to {url}")
        page.goto(url, wait_until="load")

        self.logger.info("Clicking Sales List button...")
        sales_list_btn = page.wait_for_selector(
            Selectors.SALES_LIST_BUTTON, timeout=timeout
        )
        sales_list_btn.click()

        sales_list_url = page.url
        self.logger.info(f"Sales List URL: {sales_list_url}")

        return sales_list_url

    def _scrape_all_months(
        self, page, sales_list_url, scrape_plan, timeout, page_load_wait
    ):
        all_html = []

        for year, month_list in scrape_plan:
            self.logger.info(f"Starting year {year}")

            for month in month_list:
                self.logger.info(f"Scraping {month} {year}...")

                try:
                    # Click on month link
                    month_selector = f"a[aria-label='View {month}, {year} Sales List']"
                    month_link = page.wait_for_selector(month_selector, timeout=timeout)
                    month_link.click()
                    page.wait_for_load_state("networkidle")
                    time.sleep(page_load_wait)

                    # Scrape all pages for this month
                    month_html = self._scrape_month_data(page, timeout)
                    all_html.extend(month_html)

                    # Return to main sales list page
                    self.logger.info("Returning to Sales List...")
                    page.goto(sales_list_url, wait_until="networkidle")
                    time.sleep(self.NAVIGATION_WAIT)

                except Exception as e:
                    self.logger.error(f"Failed to scrape {month} {year}: {e}")
                    # Continue with next month instead of failing completely
                    try:
                        page.goto(sales_list_url, wait_until="networkidle")
                        time.sleep(self.NAVIGATION_WAIT)
                    except Exception:
                        self.logger.error("Failed to return to sales list")
                        raise

        return all_html

    def __del__(self):
        """Cleanup browser process if it exists"""
        if self.browser_process:
            try:
                self.browser_process.terminate()
                self.browser_process.wait(timeout=5)
            except Exception:
                pass
