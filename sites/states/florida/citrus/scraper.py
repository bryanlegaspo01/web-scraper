"""Citrus County scraper implementation – detail-page flow"""

import time

from selenium.common.exceptions import (
    NoSuchElementException,
    StaleElementReferenceException,
    TimeoutException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from core.base.scraper import BaseScraper
from core.logger import get_logger

from .selectors import Selectors


class CitrusScraper(BaseScraper):
    """Scraper for Citrus County Surplus Funds site.

    Flow
    ----
    1. Navigate to site URL.
    2. Click "Surplus Funds" tab.
    3. Click "Search for Surplus Funds" -> results table appears.
    4. For every page:
       a. Count visible data rows.
       b. For each row (by index, re-locating after every navigation):
          - Click the row / its anchor.
          - Wait for the detail page to load.
          - Extract the seven target fields from the detail view.
          - Click "Back to Search Results".
          - Wait for the results table to re-appear.
          - If dropped back to page 1, jump directly to correct page via
            the page-number input (one step, no matter how deep the page).
       c. Click the Next-page button; stop when disabled.
    5. Return a list of dicts (one per case).
    """

    def __init__(self, config, driver):
        super().__init__(config, driver)
        self.logger = get_logger("florida.citrus")
        self._wait_timeout = config["scraping"].get("wait_timeout", 20)
        self._current_page = 1  # Track which page we are on

    # ------------------------------------------------------------------ #
    # Public entry point
    # ------------------------------------------------------------------ #

    def scrape(self):
        """Return a list of detail dicts scraped from every page."""
        try:
            self.logger.info(f"Navigating to {self.config['site']['url']}")
            self.driver.get(self.config["site"]["url"])

            self._click_surplus_funds_button()
            self._click_search_button()

            all_records = self._scrape_all_pages()

            self.logger.info(
                f"Scraping complete - {len(all_records)} records collected"
            )
            return all_records

        except Exception as exc:
            self.logger.error(f"Fatal error during scraping: {exc}")
            raise

    # ------------------------------------------------------------------ #
    # Navigation helpers
    # ------------------------------------------------------------------ #

    def _click_surplus_funds_button(self):
        wait_time = self.config["scraping"].get("surplus_funds_button_wait", 10)
        self.logger.info("Waiting for 'Surplus Funds' button...")
        wait = WebDriverWait(self.driver, wait_time)
        btn = wait.until(
            EC.element_to_be_clickable((By.XPATH, Selectors.SURPLUS_FUNDS_BUTTON))
        )
        self.logger.info("Clicking 'Surplus Funds' button")
        btn.click()
        time.sleep(2)

    def _click_search_button(self):
        wait_time = self.config["scraping"].get("search_button_wait", 10)
        self.logger.info("Waiting for 'Search for Surplus Funds' button...")
        wait = WebDriverWait(self.driver, wait_time)
        btn = wait.until(
            EC.element_to_be_clickable((By.XPATH, Selectors.SEARCH_BUTTON))
        )
        self.logger.info("Clicking 'Search for Surplus Funds' button")
        btn.click()
        table_wait = self.config["scraping"].get("table_load_wait", 10)
        WebDriverWait(self.driver, table_wait).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, Selectors.TABLE))
        )
        time.sleep(2)

    # ------------------------------------------------------------------ #
    # Main scrape loop
    # ------------------------------------------------------------------ #

    def _scrape_all_pages(self):
        all_records = []
        page_number = 1
        self._current_page = 1
        max_records = self.config["scraping"].get("max_records") or float("inf")

        while True:
            self.logger.info(f"--- Page {page_number} ---")
            page_records = self._scrape_current_page()
            all_records.extend(page_records)
            self.logger.info(
                f"Page {page_number}: collected {len(page_records)} records "
                f"(running total: {len(all_records)})"
            )

            if len(all_records) >= max_records:
                self.logger.info(f"Reached max_records limit ({max_records}), stopping")
                break

            if not self._go_to_next_page():
                self.logger.info("No more pages.")
                break

            page_number += 1
            self._current_page = page_number
            time.sleep(self.config["scraping"].get("pagination_wait", 5))

        return all_records

    # ------------------------------------------------------------------ #
    # Per-page scraping
    # ------------------------------------------------------------------ #

    def _scrape_current_page(self):
        """Click every data row on the current page, scrape its detail, go back."""
        self._wait_for_table()

        row_count = self._count_data_rows()
        self.logger.info(f"Found {row_count} data rows on this page")

        records = []
        for row_index in range(row_count):
            record = self._scrape_row(row_index)
            if record:
                records.append(record)

        return records

    def _scrape_row(self, row_index):
        """Click row[row_index], scrape detail, navigate back. Returns dict or None."""
        try:
            # Always re-locate rows - they go stale after every back-navigation.
            rows = self._get_data_rows()
            if row_index >= len(rows):
                self.logger.warning(
                    f"Row index {row_index} out of range ({len(rows)} rows)"
                )
                return None

            row = rows[row_index]

            # --- TEST FILTER ---
            test_case = self.config["scraping"].get("test_case")
            if test_case:
                cells = row.find_elements(By.TAG_NAME, "td")
                row_case = cells[1].text.strip() if len(cells) > 1 else ""
                if row_case != test_case:
                    self.logger.info(
                        f"  Skipping row {row_index + 1} ({row_case}) - not target case"
                    )
                    return None
            # --- END TEST FILTER ---

            self.logger.info(f"  Clicking row {row_index + 1}/{len(rows)}")
            self._click_row(row)

            # Wait for detail page
            self._wait_for_detail_page()

            # Extract fields
            record = self._extract_detail()
            self.logger.info(f"  Extracted: {record.get('case_number', '?')}")

            # Navigate back and ensure we are on the correct page
            self._click_back()
            self._wait_for_table()
            self._ensure_correct_page()

            return record

        except StaleElementReferenceException:
            self.logger.warning(f"Stale element on row {row_index}, skipping")
            self._safe_go_back()
            return None
        except Exception as exc:
            self.logger.error(f"Error on row {row_index}: {exc}")
            self._safe_go_back()
            return None

    # ------------------------------------------------------------------ #
    # Row helpers
    # ------------------------------------------------------------------ #

    def _wait_for_table(self):
        wait = WebDriverWait(self.driver, self._wait_timeout)
        wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, Selectors.TABLE_ROWS))
        )
        time.sleep(1)

    def _count_data_rows(self):
        return len(self._get_data_rows())

    def _get_data_rows(self):
        """Return only valid data rows (skip UI / pagination rows)."""
        all_rows = self.driver.find_elements(By.CSS_SELECTOR, Selectors.TABLE_ROWS)
        data_rows = []
        for row in all_rows:
            cells = row.find_elements(By.TAG_NAME, "td")
            if len(cells) >= 3:
                row_text = row.text.strip()
                if row_text and not any(
                    kw in row_text
                    for kw in ("Results Per Page", "Page of", "Toggle Search", "Clear")
                ):
                    data_rows.append(row)
        return data_rows

    def _click_row(self, row):
        """Click the first anchor inside the row, or the row's first td."""
        try:
            anchor = row.find_element(By.CSS_SELECTOR, "td a")
            self.driver.execute_script("arguments[0].click();", anchor)
        except NoSuchElementException:
            first_td = row.find_element(By.TAG_NAME, "td")
            self.driver.execute_script("arguments[0].click();", first_td)

    # ------------------------------------------------------------------ #
    # Page position helpers
    # ------------------------------------------------------------------ #

    def _get_current_page_number(self):
        """Read the active page number from the jqGrid page input field."""
        try:
            page_input = self.driver.find_element(By.CSS_SELECTOR, "input.ui-pg-input")
            val = page_input.get_attribute("value") or page_input.text
            return int(val.strip())
        except (NoSuchElementException, ValueError):
            pass

        try:
            import re

            page_info = self.driver.find_element(By.XPATH, Selectors.PAGE_INFO)
            match = re.search(r"Page\s+(\d+)\s+of", page_info.text)
            if match:
                return int(match.group(1))
        except (NoSuchElementException, AttributeError):
            pass

        return None

    def _ensure_correct_page(self):
        """
        After clicking Back, check if the site dropped us to the wrong page.
        If so, jump directly to the correct page by typing into the jqGrid
        page-number input — one action regardless of how far away it is.
        """
        if self._current_page <= 1:
            return  # Already on page 1, nothing to do

        actual_page = self._get_current_page_number()
        self.logger.info(
            f"After back-navigation: on page {actual_page}, expected page {self._current_page}"
        )

        if actual_page == self._current_page:
            return  # Already on the right page

        self.logger.info(
            f"Page mismatch - jumping directly to page {self._current_page} via page input"
        )
        self._jump_to_page(self._current_page)

    def _jump_to_page(self, target_page):
        """
        Jump directly to target_page by clearing the jqGrid page-number input,
        typing the target page number, and pressing Enter.
        This is instant — no matter how many pages away the target is.
        """
        try:
            wait = WebDriverWait(self.driver, self._wait_timeout)
            page_input = wait.until(
                EC.element_to_be_clickable((By.CSS_SELECTOR, "input.ui-pg-input"))
            )

            # Clear and type the target page number
            page_input.click()
            page_input.clear()
            page_input.send_keys(str(target_page))
            page_input.send_keys(Keys.ENTER)

            # Wait for the table to reload with the new page's data
            time.sleep(1)
            self._wait_for_table()

            actual = self._get_current_page_number()
            self.logger.info(f"Jumped to page {actual}")

        except (TimeoutException, NoSuchElementException) as exc:
            self.logger.warning(
                f"Could not find page input to jump to page {target_page}: {exc}. "
                f"Falling back to clicking Next sequentially."
            )
            self._jump_to_page_fallback(target_page)

    def _jump_to_page_fallback(self, target_page):
        """
        Fallback: click Next sequentially from page 1 to target_page.
        Only used if the page input field cannot be found.
        """
        current = self._get_current_page_number() or 1
        while current < target_page:
            if not self._go_to_next_page():
                self.logger.error("Fallback pagination: could not advance to next page")
                break
            current += 1
            time.sleep(self.config["scraping"].get("pagination_wait", 5))
            self._wait_for_table()

    # ------------------------------------------------------------------ #
    # Detail page helpers
    # ------------------------------------------------------------------ #

    def _wait_for_detail_page(self):
        """Wait until we are on a detail page (back button appears)."""
        wait = WebDriverWait(self.driver, self._wait_timeout)
        try:
            wait.until(
                EC.presence_of_element_located((By.XPATH, Selectors.BACK_BUTTON))
            )
        except TimeoutException:
            self.logger.warning("Back button not found - proceeding anyway")
            time.sleep(2)

    def _extract_detail(self):
        """
        Parse the detail page.

        Walks every <tr> in the page looking for label/value cell pairs and
        maps them to the seven target fields.
        """
        record = {
            "case_number": "",
            "parcel_id": "",
            "legal_description": "",
            "applicant_names": "",
            "property_owners": "",
            "property_address": "",
            "surplus": "",
            "high_bid": "",
        }

        try:
            rows = self.driver.find_elements(
                By.CSS_SELECTOR, Selectors.DETAIL_TABLE_ROWS
            )
            for row in rows:
                cells = row.find_elements(By.TAG_NAME, "td")
                if len(cells) < 2:
                    continue
                label = cells[0].text.strip().lower()
                value = cells[1].text.strip()

                if not label or not value:
                    continue

                if "case" in label:
                    record["case_number"] = record["case_number"] or value
                elif "parcel" in label:
                    record["parcel_id"] = record["parcel_id"] or value
                elif "legal" in label:
                    record["legal_description"] = record["legal_description"] or value
                elif "applicant" in label:
                    record["applicant_names"] = record["applicant_names"] or value
                elif "owner" in label:
                    record["property_owners"] = record["property_owners"] or value
                elif "address" in label:
                    record["property_address"] = record["property_address"] or value
                elif "surplus" in label:
                    record["surplus"] = record["surplus"] or value
                elif "high bid" in label or "high_bid" in label:
                    record["high_bid"] = record["high_bid"] or value

        except Exception as exc:
            self.logger.warning(f"Detail extraction error: {exc}")

        if not record["case_number"]:
            record = self._extract_detail_fallback(record)

        return record

    def _extract_detail_fallback(self, record):
        """Fallback: scan ALL text on the page for labelled elements."""
        try:
            from bs4 import BeautifulSoup

            soup = BeautifulSoup(self.driver.page_source, "html.parser")

            def find_after_label(keywords):
                for kw in keywords:
                    for el in soup.find_all(True):
                        if el.string and kw.lower() in el.string.strip().lower():
                            sibling = el.find_next_sibling()
                            if sibling and sibling.get_text(strip=True):
                                return sibling.get_text(strip=True)
                            if el.parent:
                                parent_sib = el.parent.find_next_sibling()
                                if parent_sib:
                                    return parent_sib.get_text(strip=True)
                return ""

            record["case_number"] = record["case_number"] or find_after_label(
                ["Case #", "Case Number"]
            )
            record["parcel_id"] = record["parcel_id"] or find_after_label(
                ["Parcel ID", "Parcel Id", "Parcel"]
            )
            record["legal_description"] = record[
                "legal_description"
            ] or find_after_label(["Legal Description", "Legal"])
            record["applicant_names"] = record["applicant_names"] or find_after_label(
                ["Applicant"]
            )
            record["property_owners"] = record["property_owners"] or find_after_label(
                ["Owner", "Property Owner"]
            )
            record["property_address"] = record["property_address"] or find_after_label(
                ["Address", "Property Address"]
            )
            record["surplus"] = record["surplus"] or find_after_label(["Surplus"])
            record["high_bid"] = record["high_bid"] or find_after_label(
                ["High Bid", "High bid"]
            )

        except Exception as exc:
            self.logger.warning(f"Fallback extraction error: {exc}")

        return record

    # ------------------------------------------------------------------ #
    # Back navigation
    # ------------------------------------------------------------------ #

    def _click_back(self):
        """Click the 'Back to Search Results' button."""
        wait = WebDriverWait(self.driver, self._wait_timeout)
        try:
            btn = wait.until(
                EC.element_to_be_clickable((By.XPATH, Selectors.BACK_BUTTON))
            )
            self.driver.execute_script("arguments[0].click();", btn)
            time.sleep(1)
        except TimeoutException:
            self.logger.warning("Back button not clickable - using browser back")
            self.driver.back()
            time.sleep(2)

    def _safe_go_back(self):
        """Best-effort recovery after an error."""
        try:
            btn = self.driver.find_element(By.XPATH, Selectors.BACK_BUTTON)
            self.driver.execute_script("arguments[0].click();", btn)
            time.sleep(2)
            self._wait_for_table()
            self._ensure_correct_page()
        except Exception:
            try:
                self.driver.back()
                time.sleep(2)
                self._wait_for_table()
                self._ensure_correct_page()
            except Exception as exc:
                self.logger.error(f"Could not recover from error state: {exc}")

    # ------------------------------------------------------------------ #
    # Pagination
    # ------------------------------------------------------------------ #

    def _go_to_next_page(self):
        """Click next-page button. Returns False when on the last page."""
        try:
            disabled = self.driver.find_elements(
                By.CSS_SELECTOR, Selectors.NEXT_PAGE_DISABLED
            )
            if disabled:
                self.logger.info("Next page button is disabled - last page reached")
                return False

            wait = WebDriverWait(self.driver, 10)
            btn = wait.until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, Selectors.NEXT_PAGE_BUTTON)
                )
            )

            classes = btn.get_attribute("class") or ""
            if "ui-state-disabled" in classes:
                self.logger.info(
                    "Next page button has disabled class - last page reached"
                )
                return False

            self.driver.execute_script(
                "arguments[0].scrollIntoView({block:'center'});", btn
            )
            time.sleep(0.5)
            self.logger.info("Clicking next-page button")
            self.driver.execute_script("arguments[0].click();", btn)
            time.sleep(1)

            try:
                wait.until(EC.staleness_of(btn))
            except TimeoutException:
                pass

            return True

        except (TimeoutException, NoSuchElementException) as exc:
            self.logger.info(f"Next-page button not found - assuming last page: {exc}")
            return False
        except Exception as exc:
            self.logger.error(f"Error clicking next-page button: {exc}")
            return False
