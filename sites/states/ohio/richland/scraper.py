"""Richland County scraper using Playwright for Cloudflare-protected qPublic site"""
import logging
import time
import subprocess
import socket
from pathlib import Path
from playwright.sync_api import sync_playwright
from .selectors import Selectors


class Scraper:
    def __init__(self, config):
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.browser_process = None

    def _is_port_in_use(self, port):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            return s.connect_ex(('localhost', port)) == 0

    def _launch_edge_browser(self, port=9222):
        if self._is_port_in_use(port):
            self.logger.info(f"Browser already running on port {port}")
            return None

        edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
        user_data_dir = r"C:\selenium\EdgeProfile"

        Path(user_data_dir).mkdir(parents=True, exist_ok=True)

        cmd = [
            edge_path,
            f"--remote-debugging-port={port}",
            f"--user-data-dir={user_data_dir}"
        ]

        self.logger.info(f"Launching Edge browser on port {port}")
        process = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(3)

        return process

    def _scrape_month_data(self, page, timeout):
        all_html = []

        try:
            page.wait_for_selector(Selectors.TABLE, timeout=timeout)
            self.logger.info("Table found on page")
        except Exception:
            self.logger.warning("Table selector not found. Trying fallback 'table'...")
            page.wait_for_selector("table", timeout=timeout)

        all_html.append(page.content())
        page_num = 1
        self.logger.info(f"Collected page {page_num}")

        while True:
            next_btn = page.query_selector(Selectors.NEXT_PAGE)
            if not next_btn or not next_btn.is_visible():
                break

            self.logger.info("Clicking next page...")
            next_btn.click()

            # Wait for table to be present after navigation
            try:
                page.wait_for_selector(Selectors.TABLE, timeout=timeout)
            except Exception:
                page.wait_for_selector("table", timeout=timeout)

            all_html.append(page.content())
            page_num += 1
            self.logger.info(f"Collected page {page_num}")

        self.logger.info(f"Collected {page_num} page(s) for this month")
        return all_html

    def scrape(self) -> str:
        url = self.config['site']['url']
        timeout = self.config.get('scraping', {}).get('timeout', 30) * 1000
        page_load_wait = self.config.get('scraping', {}).get('page_load_wait', 10)
        use_cdp = self.config.get('scraping', {}).get('use_cdp', False)
        cdp_url = self.config.get('scraping', {}).get('cdp_url', 'http://localhost:9222')

        months = ['January', 'February', 'March', 'April', 'May', 'June',
                  'July', 'August', 'September', 'October', 'November', 'December']

        scrape_plan = [
            ('2024', ['January', 'February']),
            # ('2025', months),
            # ('2026', ['January'])
        ]

        all_html = []

        if use_cdp:
            port = int(cdp_url.split(':')[-1])
            self.browser_process = self._launch_edge_browser(port)

        with sync_playwright() as p:
            if use_cdp:
                self.logger.info(f"Connecting to browser at {cdp_url}")
                try:
                    browser = p.chromium.connect_over_cdp(cdp_url)
                    self.logger.info("Successfully connected to browser")
                except Exception as e:
                    self.logger.error(f"Failed to connect to browser: {e}")
                    raise

                contexts = browser.contexts
                context = contexts[0] if contexts else browser.new_context()
                pages = context.pages
                page = pages[0] if pages else context.new_page()
            else:
                headless = self.config.get('scraping', {}).get('headless', False)
                user_agent = self.config.get('headers', {}).get(
                    'User-Agent',
                    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                    '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
                )

                self.logger.info("Launching new browser instance")
                browser = p.chromium.launch(headless=headless)
                context = browser.new_context(
                    user_agent=user_agent,
                    viewport={'width': 1920, 'height': 1080},
                    java_script_enabled=True,
                )
                page = context.new_page()

            page.set_default_timeout(timeout)

            self.logger.info(f"Navigating to {url}")
            page.goto(url, wait_until='load')

            self.logger.info("Clicking Sales List button...")
            sales_list_btn = page.wait_for_selector(Selectors.SALES_LIST_BUTTON, timeout=timeout)
            sales_list_btn.click()

            sales_list_url = page.url
            self.logger.info(f"Sales List URL: {sales_list_url}")

            for year, month_list in scrape_plan:
                self.logger.info(f"Starting year {year}")

                for month in month_list:
                    self.logger.info(f"Scraping {month} {year}...")

                    month_selector = f"a[aria-label='View {month}, {year} Sales List']"
                    month_link = page.wait_for_selector(month_selector, timeout=timeout)
                    month_link.click()
                    page.wait_for_load_state('networkidle')
                    time.sleep(page_load_wait)

                    month_html = self._scrape_month_data(page, timeout)
                    all_html.extend(month_html)

                    self.logger.info(f"Returning to Sales List...")
                    page.goto(sales_list_url, wait_until='networkidle')
                    time.sleep(2)

            self.logger.info(f"Scraping complete. Total pages collected: {len(all_html)}")

            if not use_cdp:
                browser.close()
            else:
                self.logger.info("Leaving browser open (CDP mode)")

        return "\n<!-- PAGE_BREAK -->\n".join(all_html)
