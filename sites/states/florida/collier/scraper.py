import re
import time
import requests

from selenium import webdriver
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    StaleElementReferenceException,
    WebDriverException,
)

from .selectors import Selectors


class CollierScraper:
    """Scraper for Collier County excess proceeds PDF + Appraiser enrichment"""

    def __init__(self, config):
        self.config = config

    # ------------------------------------------------------------------ #
    #  PDF download                                                       #
    # ------------------------------------------------------------------ #

    def scrape(self) -> bytes:
        """Download the excess-proceeds PDF and return raw bytes."""
        url = self.config["site"]["url"]
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0 Safari/537.36"
            )
        }
        response = requests.get(url, headers=headers, timeout=60)
        response.raise_for_status()
        return response.content

    # ------------------------------------------------------------------ #
    #  Selenium driver                                                    #
    # ------------------------------------------------------------------ #

    def _build_driver(self):
        opts = ChromeOptions()
        appraiser_cfg = self.config.get("appraiser", {})
        headless = appraiser_cfg.get("headless", True)

        if headless:
            opts.add_argument("--headless=new")

        opts.add_argument("--disable-gpu")
        opts.add_argument("--disable-software-rasterizer")
        opts.add_argument("--no-sandbox")
        opts.add_argument("--disable-dev-shm-usage")
        opts.add_argument("--window-size=1400,1000")

        driver = webdriver.Chrome(options=opts)
        driver.set_page_load_timeout(60)
        return driver

    # ------------------------------------------------------------------ #
    #  Frame helpers                                                      #
    # ------------------------------------------------------------------ #

    def _switch_to_default(self, driver):
        driver.switch_to.default_content()

    def _all_frames(self, driver):
        frames = []
        try:
            frames.extend(driver.find_elements(By.TAG_NAME, "frame"))
        except Exception:
            pass
        try:
            frames.extend(driver.find_elements(By.TAG_NAME, "iframe"))
        except Exception:
            pass
        return frames

    def _find_frame_with_element(self, driver, by, value):
        self._switch_to_default(driver)
        for fr in self._all_frames(driver):
            try:
                self._switch_to_default(driver)
                driver.switch_to.frame(fr)
                if driver.find_elements(by, value):
                    return fr
            except Exception:
                pass
        self._switch_to_default(driver)
        return None

    def _switch_to_results_frame(self, driver) -> bool:
        """Switch into the frame containing any result marker."""
        self._switch_to_default(driver)

        # check default content first
        for eid in Selectors.RESULT_MARKER_IDS:
            try:
                if driver.find_elements(By.ID, eid):
                    return True
            except Exception:
                pass

        # scan frames
        for fr in self._all_frames(driver):
            try:
                self._switch_to_default(driver)
                driver.switch_to.frame(fr)
                for eid in Selectors.RESULT_MARKER_IDS:
                    if driver.find_elements(By.ID, eid):
                        return True
            except Exception:
                pass

        self._switch_to_default(driver)
        return False

    # ------------------------------------------------------------------ #
    #  DOM helpers                                                        #
    # ------------------------------------------------------------------ #

    def _get_text(self, driver, element_id):
        els = driver.find_elements(By.ID, element_id)
        return els[0].text.strip() if els else ""

    def _dismiss_no_results_popup(self, driver) -> bool:
        buttons = driver.find_elements(*Selectors.SEL_NO_RECORD_OK_BTN)
        if buttons:
            try:
                driver.execute_script("arguments[0].click();", buttons[0])
            except Exception:
                try:
                    buttons[0].click()
                except Exception:
                    pass
            return True
        return False

    # ------------------------------------------------------------------ #
    #  Reliable input setting                                              #
    # ------------------------------------------------------------------ #

    def _set_input_value_reliably(
        self, driver, wait, locator, value: str, retries: int = 2
    ) -> bool:
        for _ in range(retries + 1):
            try:
                el = wait.until(EC.element_to_be_clickable(locator))
                driver.execute_script(
                    "arguments[0].scrollIntoView({block:'center'});", el
                )
                time.sleep(0.05)
                el.click()
                time.sleep(0.05)

                el.send_keys(Keys.CONTROL, "a")
                el.send_keys(Keys.BACKSPACE)
                time.sleep(0.05)

                driver.execute_script(
                    """
                    const el = arguments[0];
                    const val = arguments[1];
                    el.value = val;
                    el.dispatchEvent(new Event('input', {bubbles:true}));
                    el.dispatchEvent(new Event('change', {bubbles:true}));
                    """,
                    el,
                    value,
                )
                time.sleep(0.12)

                current = (el.get_attribute("value") or "").strip()
                if current == value:
                    return True

                el.click()
                time.sleep(0.05)
                el.send_keys(value)
                time.sleep(0.12)
                current = (el.get_attribute("value") or "").strip()
                if current == value:
                    return True
            except Exception:
                pass
        return False

    # ------------------------------------------------------------------ #
    #  Parcel normalization                                                #
    # ------------------------------------------------------------------ #

    def _normalize_parcel_id(self, pid: str) -> str:
        digits = re.sub(r"\D+", "", pid or "")
        if not digits:
            return ""
        if len(digits) < 11:
            digits = digits.zfill(11)
        return digits

    # ------------------------------------------------------------------ #
    #  Owner parsing (address detection)                                   #
    # ------------------------------------------------------------------ #

    _ZIP_RE = re.compile(r"\b\d{5}(-\d{4})?\b")
    _STREET_NUM_RE = re.compile(r"^\d{1,6}\s+\S+")
    _POBOX_RE = re.compile(r"\bP\.?\s*O\.?\s*BOX\b|\bPO\s*BOX\b", re.IGNORECASE)
    _ADDR_KEYWORDS_RE = re.compile(
        r"\b(ST|AVE|AVENUE|BLVD|RD|ROAD|DR|DRIVE|LN|LANE|CT|COURT|CIR|CIRCLE|HWY|HIGHWAY|PKWY|PARKWAY|WAY|PL|PLACE|TER|TERRACE|TRL|TRAIL)\b",
        re.IGNORECASE,
    )

    def _looks_like_address(self, s: str) -> bool:
        if not s:
            return False
        t = s.strip()
        if self._POBOX_RE.search(t):
            return True
        if self._ZIP_RE.search(t):
            return True
        if self._STREET_NUM_RE.match(t):
            return True
        if self._ADDR_KEYWORDS_RE.search(t):
            return True
        return False

    def _parse_owner_name_address(self, owner1, owner2, owner3, owner4):
        lines = [
            ln.strip() for ln in [owner1, owner2, owner3, owner4] if (ln or "").strip()
        ]
        if not lines:
            return "", ""

        addr_idx = None
        for i in range(1, len(lines)):
            if self._looks_like_address(lines[i]):
                addr_idx = i
                break

        if addr_idx is None:
            if len(lines) >= 4 and (
                re.search(r"\d", lines[-1]) or self._ZIP_RE.search(lines[-1])
            ):
                return " ".join(lines[:-1]).strip(), lines[-1].strip()
            return " ".join(lines).strip(), ""

        return " ".join(lines[:addr_idx]).strip(), ", ".join(lines[addr_idx:]).strip(
            ", "
        ).strip()

    # ------------------------------------------------------------------ #
    #  Result waiting helpers                                              #
    # ------------------------------------------------------------------ #

    def _any_result_present(self, driver) -> bool:
        for eid in Selectors.RESULT_MARKER_IDS:
            if self._get_text(driver, eid):
                return True
        return False

    def _settle_until_stable(self, driver, max_seconds=10.0, stable_seconds=1.25):
        def sig():
            return "|".join(
                self._get_text(driver, eid) for eid in Selectors.RESULT_MARKER_IDS
            )

        start = time.time()
        last_sig = sig()
        last_change = time.time()

        while time.time() - start < max_seconds:
            s = sig()
            if s != last_sig:
                last_sig = s
                last_change = time.time()
            else:
                if time.time() - last_change >= stable_seconds:
                    return
            time.sleep(0.25)

    def _wait_for_non_empty_result_any_frame(self, driver, max_seconds=30.0) -> str:
        end = time.time() + max_seconds

        while time.time() < end:
            if self._dismiss_no_results_popup(driver):
                return "no_record"

            self._switch_to_results_frame(driver)

            if self._any_result_present(driver):
                return "ok"

            time.sleep(0.35)

        return "timeout"

    # ------------------------------------------------------------------ #
    #  Appraiser enrichment                                                #
    # ------------------------------------------------------------------ #

    def enrich_items_with_appraiser(self, items, logger=None):
        appraiser_cfg = self.config.get("appraiser", {})
        if not appraiser_cfg.get("enabled", False):
            return items

        SEARCH_URL = appraiser_cfg["url"]
        timeout = int(appraiser_cfg.get("timeout", 25))
        sleep_after = float(appraiser_cfg.get("sleep_after_search_seconds", 0.3))

        driver = self._build_driver()
        wait = WebDriverWait(driver, timeout)

        def _load_search_page():
            driver.get(SEARCH_URL)
            time.sleep(1.2)
            wait.until(lambda d: len(self._all_frames(d)) > 0)
            return self._find_frame_with_element(driver, *Selectors.SEL_PARCEL_INPUT)

        enriched_items = []

        try:
            if _load_search_page() is None:
                raise RuntimeError(
                    "ParcelID input not found — site structure/state changed."
                )

            for idx, item in enumerate(items, start=1):
                raw_pid = (item.get("property_id") or "").strip()
                pid = self._normalize_parcel_id(raw_pid)

                if not pid:
                    item["owner_name"] = ""
                    item["owner_address"] = ""
                    item["latest_sale_price"] = ""
                    enriched_items.append(item)
                    continue

                if logger:
                    logger.info(
                        f"[Appraiser] ({idx}/{len(items)}) Parcel: {raw_pid} -> {pid}"
                    )

                if _load_search_page() is None:
                    item["owner_name"] = ""
                    item["owner_address"] = ""
                    item["latest_sale_price"] = ""
                    enriched_items.append(item)
                    continue

                try:
                    # Parcel tab
                    try:
                        tabs = driver.find_elements(*Selectors.SEL_PARCEL_TAB)
                        if tabs:
                            driver.execute_script("arguments[0].click();", tabs[0])
                            time.sleep(0.15)
                    except Exception:
                        pass

                    ok = self._set_input_value_reliably(
                        driver, wait, Selectors.SEL_PARCEL_INPUT, pid, retries=2
                    )
                    if not ok:
                        if logger:
                            logger.warning(
                                f"[Appraiser] {pid} → failed to type ParcelID, reloading and retrying once."
                            )
                        if _load_search_page() is None:
                            item["owner_name"] = ""
                            item["owner_address"] = ""
                            item["latest_sale_price"] = ""
                            enriched_items.append(item)
                            continue

                        try:
                            tabs = driver.find_elements(*Selectors.SEL_PARCEL_TAB)
                            if tabs:
                                driver.execute_script("arguments[0].click();", tabs[0])
                                time.sleep(0.15)
                        except Exception:
                            pass

                        ok = self._set_input_value_reliably(
                            driver, wait, Selectors.SEL_PARCEL_INPUT, pid, retries=2
                        )
                        if not ok:
                            if logger:
                                logger.warning(
                                    f"[Appraiser] {pid} → still failed to type ParcelID, skipping enrichment."
                                )
                            item["owner_name"] = ""
                            item["owner_address"] = ""
                            item["latest_sale_price"] = ""
                            enriched_items.append(item)
                            continue

                    btn = wait.until(
                        EC.element_to_be_clickable(Selectors.SEL_SEARCH_BTN)
                    )
                    driver.execute_script("arguments[0].click();", btn)
                    time.sleep(sleep_after)

                    # hard wait with frame scanning
                    outcome = self._wait_for_non_empty_result_any_frame(
                        driver, max_seconds=30.0
                    )

                    if outcome == "no_record":
                        if logger:
                            logger.info(
                                f"[Appraiser] {pid} → no record found, dropping from output."
                            )
                        continue

                    if outcome != "ok":
                        if logger:
                            logger.info(
                                f"[Appraiser] {pid} → no visible result after wait, keeping base row w/ blanks."
                            )
                        item["owner_name"] = ""
                        item["owner_address"] = ""
                        item["latest_sale_price"] = ""
                        enriched_items.append(item)
                        continue

                    self._settle_until_stable(
                        driver, max_seconds=10.0, stable_seconds=1.25
                    )
                    self._switch_to_results_frame(driver)

                    owner1 = self._get_text(driver, Selectors.RESULT_OWNER_1)
                    owner2 = self._get_text(driver, Selectors.RESULT_OWNER_2)
                    owner3 = self._get_text(driver, Selectors.RESULT_OWNER_3)
                    owner4 = self._get_text(driver, Selectors.RESULT_OWNER_4)

                    owner_name, owner_address = self._parse_owner_name_address(
                        owner1, owner2, owner3, owner4
                    )
                    sale_price = re.sub(
                        r"\$\s+",
                        "$",
                        self._get_text(driver, Selectors.RESULT_SALE_AMOUNT_1),
                    ).strip()

                    item["owner_name"] = owner_name
                    item["owner_address"] = owner_address
                    item["latest_sale_price"] = sale_price
                    enriched_items.append(item)

                    if logger:
                        logger.info(
                            f"[Appraiser] {pid} → "
                            f"name={item['owner_name']!r} "
                            f"address={item['owner_address']!r} "
                            f"sale={item['latest_sale_price']!r}"
                        )

                except (
                    TimeoutException,
                    StaleElementReferenceException,
                    WebDriverException,
                ) as exc:
                    if logger:
                        logger.warning(
                            f"[Appraiser] Error on {pid}: {type(exc).__name__} {repr(exc)}",
                            exc_info=True,
                        )
                    item["owner_name"] = ""
                    item["owner_address"] = ""
                    item["latest_sale_price"] = ""
                    enriched_items.append(item)

                except Exception as exc:
                    if logger:
                        logger.warning(
                            f"[Appraiser] Error on {pid}: {type(exc).__name__} {repr(exc)}",
                            exc_info=True,
                        )
                    item["owner_name"] = ""
                    item["owner_address"] = ""
                    item["latest_sale_price"] = ""
                    enriched_items.append(item)

                finally:
                    self._switch_to_default(driver)

            return enriched_items

        finally:
            try:
                driver.quit()
            except Exception:
                pass
