import time
import requests
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    NoSuchElementException,
)

from .selectors import Selectors


# =============================================================================
# Phase 1 — Static scrape (requests)
# =============================================================================


class ManateeScraper:
    """Fetch the Manatee County unclaimed-funds page with a plain HTTP GET."""

    def __init__(self, config):
        self.config = config

    def scrape(self):
        url = self.config["site"]["url"]
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            )
        }
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        return response.text


# =============================================================================
# Phase 2 — RealTDM enrichment
# =============================================================================


class RealTDMEnricher:
    """Scrape parcel_id for every case_number from RealTDM.

    Owns the Chrome driver for the entire session (Phase 2 + Phase 3).
    """

    STATUS_OK = "ok"
    STATUS_FAILED = "failed"
    STATUS_SKIPPED = "skipped"

    def __init__(self, config):
        cfg = config.get("realtdm", {})
        self.enabled = cfg.get("enabled", False)
        self.base_url = cfg.get(
            "base_url", "https://manatee.realtdm.com/public/cases/list"
        )
        self.user_data_dir = cfg.get("chrome_user_data_dir", "")
        self.profile_dir = cfg.get("chrome_profile", "Default")
        self.delay = float(cfg.get("delay_between_cases_sec", 2))
        self.page_timeout = int(cfg.get("page_load_timeout", 30))
        self.wait_timeout = int(cfg.get("element_wait_timeout", 15))
        self._driver = None
        self._page_loaded = False

    def get_driver(self):
        return self._driver

    def start_driver(self):
        opts = Options()
        if self.user_data_dir:
            opts.add_argument(f"--user-data-dir={self.user_data_dir}")
            opts.add_argument(f"--profile-directory={self.profile_dir}")
        opts.add_argument("--no-sandbox")
        opts.add_argument("--disable-dev-shm-usage")
        opts.add_argument("--disable-blink-features=AutomationControlled")
        opts.add_experimental_option("excludeSwitches", ["enable-automation"])
        opts.add_experimental_option("useAutomationExtension", False)
        driver = webdriver.Chrome(options=opts)
        driver.set_page_load_timeout(self.page_timeout)
        self._driver = driver
        self._page_loaded = False

    def quit_driver(self):
        if self._driver:
            try:
                self._driver.quit()
            except Exception:
                pass
            finally:
                self._driver = None
                self._page_loaded = False

    def enrich_items(self, items):
        if not self.enabled:
            for item in items:
                self._stamp(item, self.STATUS_SKIPPED, "")
            return items

        for item in items:
            case_number = item.get("case_number", "").strip()
            if not case_number:
                self._stamp(item, self.STATUS_SKIPPED, "")
                continue
            try:
                parcel_id = self._fetch_parcel_id(case_number)
                self._stamp(item, self.STATUS_OK, parcel_id)
            except Exception as exc:
                print(
                    f"[RealTDMEnricher] FAILED case={case_number!r} "
                    f"— {type(exc).__name__}: {exc}"
                )
                self._stamp(item, self.STATUS_FAILED, "")
                self._load_search_page(force=True)
            time.sleep(self.delay)

        return items

    def _fetch_parcel_id(self, case_number):
        wait = WebDriverWait(self._driver, self.wait_timeout)
        self._load_search_page()
        self._open_filter_panel(wait)

        case_input = wait.until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, Selectors.REALTDM_CASE_NUMBER_INPUT)
            )
        )
        case_input.clear()
        case_input.send_keys(case_number)

        search_btn = wait.until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, Selectors.REALTDM_SEARCH_BUTTON)
            )
        )
        search_btn.click()

        wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, Selectors.REALTDM_RESULT_ROWS)
            )
        )

        result_rows = self._driver.find_elements(
            By.CSS_SELECTOR, Selectors.REALTDM_RESULT_ROWS
        )
        if not result_rows:
            raise ValueError(f"No result rows found for case {case_number!r}")

        target_row = self._find_matching_row(result_rows, case_number)
        parcel_cell = target_row.find_element(
            By.CSS_SELECTOR, Selectors.REALTDM_RESULT_PARCEL_NUMBER_CELL
        )
        parcel_id = parcel_cell.text.strip()
        if not parcel_id:
            raise ValueError(f"Parcel number cell was empty for case {case_number!r}")

        self._click_filter_toggle(wait)
        return parcel_id

    def _open_filter_panel(self, wait):
        panel = self._driver.find_element(
            By.CSS_SELECTOR, Selectors.REALTDM_FILTER_PANEL
        )
        style = panel.get_attribute("style") or ""
        if "height: 0" in style or "height:0" in style:
            self._click_filter_toggle(wait)
        wait.until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, Selectors.REALTDM_CASE_NUMBER_INPUT)
            )
        )

    def _click_filter_toggle(self, wait):
        toggle_btn = wait.until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, Selectors.REALTDM_FILTER_TOGGLE_BTN)
            )
        )
        toggle_btn.click()

    def _find_matching_row(self, result_rows, case_number):
        for row in result_rows:
            try:
                cell_text = row.find_element(
                    By.CSS_SELECTOR, Selectors.REALTDM_RESULT_CASE_NUMBER_CELL
                ).text.strip()
                if cell_text == case_number:
                    return row
            except NoSuchElementException:
                continue
        print(
            f"[RealTDMEnricher] WARN: no exact match for {case_number!r} "
            f"— falling back to first row"
        )
        return result_rows[0]

    def _load_search_page(self, force=False):
        if not self._page_loaded or force:
            self._driver.get(self.base_url)
            WebDriverWait(self._driver, self.wait_timeout).until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, Selectors.REALTDM_CASE_NUMBER_INPUT)
                )
            )
            self._page_loaded = True

    @staticmethod
    def _stamp(item, status, parcel_id):
        item["parcel_id"] = parcel_id
        item["enrichment_status"] = status


# =============================================================================
# Phase 3 — Manatee PAO parcel page
# =============================================================================


class PAOEnricher:
    PARCEL_URL_TEMPLATE = "https://www.manateepao.gov/parcel/?parid={parcel_id}"

    def __init__(self, config, driver):
        cfg = config.get("pao", {})
        self.enabled = cfg.get("enabled", False)
        self.url_template = cfg.get("parcel_url_template", self.PARCEL_URL_TEMPLATE)
        self.delay = float(cfg.get("delay_between_cases_sec", 2))
        self.page_timeout = int(cfg.get("page_load_timeout", 30))
        self.wait_timeout = int(cfg.get("element_wait_timeout", 15))

        self._driver = driver
        self._realtdm_handle = None
        self._pao_handle = None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def enrich_items(self, items):
        if not self.enabled:
            for item in items:
                item.setdefault("situs_address", "")
                item.setdefault("sale_price", "")
            return items

        self._open_pao_tab()
        try:
            for item in items:
                parcel_id = item.get("parcel_id", "").strip()
                if not parcel_id:
                    item["situs_address"] = ""
                    item["sale_price"] = ""
                    item["pao_status"] = "skipped"
                    continue
                try:
                    situs_address, sale_price = self._fetch_pao_data(parcel_id)
                    item["situs_address"] = situs_address
                    item["sale_price"] = sale_price
                    item["pao_status"] = "ok"
                except Exception as exc:
                    print(
                        f"[PAOEnricher] FAILED parcel={parcel_id!r} "
                        f"— {type(exc).__name__}: {exc}"
                    )
                    item["situs_address"] = ""
                    item["sale_price"] = ""
                    item["pao_status"] = "failed"
                time.sleep(self.delay)
        finally:
            self._close_pao_tab()

        return items

    # ------------------------------------------------------------------
    # Tab management
    # ------------------------------------------------------------------

    def _open_pao_tab(self):
        self._realtdm_handle = self._driver.current_window_handle
        self._driver.execute_script("window.open('about:blank', '_blank');")
        self._pao_handle = self._driver.window_handles[-1]
        self._driver.switch_to.window(self._pao_handle)
        self._driver.set_page_load_timeout(self.page_timeout)

    def _close_pao_tab(self):
        try:
            if self._pao_handle in self._driver.window_handles:
                self._driver.switch_to.window(self._pao_handle)
                self._driver.close()
        except Exception:
            pass
        finally:
            try:
                if self._realtdm_handle in self._driver.window_handles:
                    self._driver.switch_to.window(self._realtdm_handle)
            except Exception:
                pass

    # ------------------------------------------------------------------
    # Core flow
    # ------------------------------------------------------------------

    def _fetch_pao_data(self, parcel_id):
        from bs4 import BeautifulSoup

        parcel_url = self.url_template.format(parcel_id=parcel_id)
        self._driver.get(parcel_url)

        wait = WebDriverWait(self._driver, self.wait_timeout)

        wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, Selectors.PAO_SALES_TABLE_BODY)
            )
        )

        # Extra small pause to let DataTables finish rendering rows if any exist
        time.sleep(0.5)

        soup = BeautifulSoup(self._driver.page_source, "html.parser")

        situs_address = self._extract_situs_address(soup, parcel_id)
        sale_price = self._extract_sale_price(soup, parcel_id)

        return situs_address, sale_price

    # ------------------------------------------------------------------
    # Situs Address
    # ------------------------------------------------------------------

    def _extract_situs_address(self, soup, parcel_id):
        """Find the div containing 'Situs Address:' then grab the next sibling element."""

        label_div = None
        for div in soup.select("div.col-sm-2"):
            if "situs address" in div.get_text(strip=True).lower():
                label_div = div
                break

        if label_div:
            sibling = label_div.find_next_sibling()
            if sibling:
                for span in sibling.select(".pao-sr-only"):
                    span.decompose()
                return sibling.get_text(strip=True)

        print(f"[PAOEnricher] WARN: situs_address not found for parcel {parcel_id!r}")
        return ""

    # ------------------------------------------------------------------
    # Sale Price
    # ------------------------------------------------------------------

    def _extract_sale_price(self, soup, parcel_id):
        table = soup.select_one(Selectors.PAO_SALES_TABLE)
        if not table:
            print(f"[PAOEnricher] WARN: sales table not found for parcel {parcel_id!r}")
            return ""

        for row in table.select("tbody tr"):
            cells = row.select("td")
            if len(cells) < 6:
                continue
            price_text = cells[5].get_text(strip=True)
            if price_text:
                return price_text

        return ""

    # ------------------------------------------------------------------
    # Stamp
    # ------------------------------------------------------------------

    @staticmethod
    def _stamp(item, status, situs_address, sale_price):
        item["situs_address"] = situs_address
        item["sale_price"] = sale_price
        item["pao_status"] = status
