import io
import random
import re
import time
import pdfplumber
import requests
from core.base.scraper import BaseScraper
from sites.states.ohio.montgomery.parser import MontgomeryParser
from sites.states.ohio.montgomery.selectors import (
    CASE_NUMBER_INPUT,
    RESULTS_ROWS,
)


def _jitter(min_s: float = 0.5, max_s: float = 1.8) -> None:
    # Sleep for a random duration to mimic human think time.
    time.sleep(random.uniform(min_s, max_s))


def _human_type(page, selector: str, text: str) -> None:
    # Click a field then type each character with a randomized delay
    page.click(selector)
    _jitter(0.2, 0.6)
    page.fill(selector, "")
    _jitter(0.1, 0.3)
    for char in text:
        page.type(selector, char, delay=random.randint(50, 180))
    _jitter(0.2, 0.5)


def _human_click(page, selector: str) -> None:
    # Move to element with slight offset then click, like a real user
    locator = page.locator(selector).first
    box = locator.bounding_box()
    if box:
        x = box["x"] + box["width"] * random.uniform(0.3, 0.7)
        y = box["y"] + box["height"] * random.uniform(0.3, 0.7)
        page.mouse.move(x, y, steps=random.randint(8, 20))
        _jitter(0.1, 0.4)
        page.mouse.click(x, y)
    else:
        locator.click()
    _jitter(0.3, 0.8)


def _random_mouse_wander(page) -> None:
    # Move the mouse around randomly to simulate idle human movement
    viewport = page.viewport_size or {"width": 1280, "height": 720}
    steps = random.randint(2, 4)
    for _ in range(steps):
        x = random.randint(100, viewport["width"] - 100)
        y = random.randint(100, viewport["height"] - 100)
        page.mouse.move(x, y, steps=random.randint(5, 15))
        _jitter(0.1, 0.3)


def _wait_for_content(page, selector: str, timeout: int = 30_000) -> bool:
    # Wait for a selector to appear AND have non-empty text
    # Returns True if content loaded, False if timed out
    try:
        page.wait_for_selector(selector, state="attached", timeout=timeout)
        # Also wait until the element has actual text content
        page.wait_for_function(
            f"""() => {{
                const el = document.querySelector('{selector}');
                return el && el.innerText && el.innerText.trim().length > 0;
            }}""",
            timeout=timeout,
        )
        return True
    except Exception:
        return False


def _click_agree_button(page) -> bool:
    """Try to click an 'I Agree' or 'Accept' button if present (cookie consent/disclaimer).

    Returns True if a button was found and clicked, False if no button was found.
    """
    from sites.states.ohio.montgomery.selectors import AGREE_BUTTON_SELECTORS

    for selector in AGREE_BUTTON_SELECTORS:
        try:
            locator = page.locator(selector)
            if locator.count() > 0 and locator.first.is_visible():
                print(f"[scraper]   -> Clicking agree button: {selector}")
                _human_click(page, selector)
                _jitter(0.5, 1.0)
                return True
        except Exception:
            continue
    return False


def _normalize_parcel_number(parcel: str) -> str:
    # Ensure parcel number has correct spacing
    stripped = parcel.replace(" ", "")
    if len(stripped) == 12:
        normalized = f"{stripped[:3]} {stripped[3:8]} {stripped[8:]}"
        if normalized != parcel:
            print(
                f"[scraper]   -> Parcel number normalized: '{parcel}' -> '{normalized}'"
            )
        return normalized
    return parcel


class MontgomeryScraper(BaseScraper):
    """Scraper for Montgomery County excess-funds cases."""

    def __init__(self, config: dict, driver):
        super().__init__(config, driver)
        self.parser = MontgomeryParser()
        self._records: list[dict] = []

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def scrape(self) -> list[dict]:
        # Run full scrape: PDF -> case numbers -> court portal -> records.

        from sites.states.ohio.montgomery.serializer import MontgomerySerializer

        complete_cases = MontgomerySerializer().load_complete_case_numbers(self.config)

        case_numbers = self._extract_case_numbers_from_pdf()
        print(f"[scraper] Found {len(case_numbers)} case number(s) in PDF.")

        records = []
        for i, entry in enumerate(case_numbers):
            case_number = entry["case_number"]
            pdf_surplus = entry.get("surplus_fund_amount")

            # Skip cases that are already fully scraped on disk
            if case_number in complete_cases:
                print(
                    f"[scraper] [{i + 1}/{len(case_numbers)}] Already complete, skipping: {case_number}"
                )
                continue

            print(
                f"[scraper] [{i + 1}/{len(case_numbers)}] Starting case: {case_number} | Excess funds: {pdf_surplus or 'NOT FOUND IN PDF'}"
            )

            record = None
            try:
                record = self._scrape_case(case_number, pdf_surplus)
            except Exception as exc:
                print(f"[scraper] Unexpected error on {case_number}: {exc}. Skipping.")

            if record:
                records.append(record)
                self._records.append(record)  # also kept on self for Ctrl+C flush
                print(f"[scraper] [{i + 1}/{len(case_numbers)}] Done: {case_number}")
            else:
                print(f"[scraper] [{i + 1}/{len(case_numbers)}] Skipped: {case_number}")

            if i < len(case_numbers) - 1:
                if i > 0 and i % random.randint(4, 7) == 0:
                    pause = random.uniform(5.0, 10.0)
                    print(
                        f"[scraper] Taking a short break ({pause:.1f}s) before next case ..."
                    )
                    time.sleep(pause)
                else:
                    _jitter(2.0, 5.0)

        print(f"[scraper] All done. {len(records)} record(s) collected.")
        return records

    # ------------------------------------------------------------------
    # Step 1 - PDF extraction
    # ------------------------------------------------------------------

    def _extract_case_numbers_from_pdf(self) -> list[dict]:
        # Download the excess-funds PDF and extract case numbers + surplus amounts

        pdf_url = self.config["pdf_url"]
        print(f"[scraper] Downloading PDF: {pdf_url}")
        response = requests.get(pdf_url, timeout=30)
        response.raise_for_status()

        entries: list[dict] = []
        seen: set[str] = set()
        case_pattern = re.compile(r"^\d{4}\s+CV\s+\d+$", re.IGNORECASE)

        with pdfplumber.open(io.BytesIO(response.content)) as pdf:
            for page in pdf.pages:
                words = page.extract_words()
                if not words:
                    continue

                lines: dict = {}
                for word in words:
                    y_key = round(word["top"] / 3) * 3
                    lines.setdefault(y_key, []).append(word)

                for y_key in sorted(lines):
                    line_words = sorted(lines[y_key], key=lambda w: w["x0"])
                    texts = [w["text"] for w in line_words]

                    case_number = None
                    for j in range(len(texts)):
                        if j + 2 < len(texts):
                            candidate = f"{texts[j]} {texts[j + 1]} {texts[j + 2]}"
                            if case_pattern.match(candidate):
                                case_number = candidate.upper()
                                break
                        if case_pattern.match(texts[j]):
                            case_number = texts[j].upper()
                            break

                    surplus = None
                    raw_tail = "".join(texts[max(0, len(texts) - 3) :])
                    amt = re.search(r"\$[\d,]+\.\d{2}$", raw_tail)
                    if amt:
                        surplus = amt.group()

                    if case_number and case_number not in seen:
                        seen.add(case_number)
                        entries.append(
                            {
                                "case_number": case_number,
                                "surplus_fund_amount": surplus,
                            }
                        )

        print(f"[pdf] Extracted {len(entries)} entries. First 3: {entries[:3]}")
        return entries

    # ------------------------------------------------------------------
    # Step 2 - Court portal search
    # ------------------------------------------------------------------

    def _scrape_case(
        self, case_number: str, pdf_surplus: str | None = None
    ) -> dict | None:
        """Search one case number and return a parsed record dict."""
        page = self.driver.page

        # 1. Return to search tab
        print("[scraper]   -> Returning to search tab ...")
        search_nav = page.locator("#navHome a")
        if search_nav.count() > 0:
            _human_click(page, "#navHome a")
            page.wait_for_load_state("networkidle")
        else:
            print("[scraper]   -> First load, navigating to portal ...")
            page.goto(self.config["court_search_url"], wait_until="networkidle")
        _jitter(1.5, 3.0)
        _random_mouse_wander(page)

        # 1b. Click "I Agree" button if disclaimer/cookie consent appears
        _click_agree_button(page)

        # 2. Type case number
        print("[scraper]   -> Typing case number ...")
        _human_type(page, CASE_NUMBER_INPUT, case_number)
        _jitter(0.8, 1.8)

        # 3. Submit search
        print("[scraper]   -> Clicking search ...")
        input_box = page.locator(CASE_NUMBER_INPUT).bounding_box()
        if input_box:
            page.mouse.move(
                input_box["x"] + input_box["width"] * random.uniform(0.3, 0.7),
                input_box["y"] + input_box["height"] * random.uniform(0.3, 0.7),
                steps=random.randint(5, 12),
            )
        _jitter(0.8, 2.0)
        page.keyboard.press("Enter")
        _jitter(0.5, 1.2)

        # 4. Wait for results
        print("[scraper]   -> Waiting for results ...")
        try:
            page.wait_for_selector(RESULTS_ROWS, state="visible", timeout=20_000)
        except Exception:
            print(f"[scraper]   -> No results found for {case_number}.")
            return None

        _jitter(1.0, 2.5)
        _random_mouse_wander(page)

        # 5. Parse results
        print("[scraper]   -> Parsing results ...")
        html = page.content()
        record = self.parser.parse_first_row(html)
        if not record:
            print(f"[scraper]   -> Parser returned no data for {case_number}.")
            return None

        if pdf_surplus:
            record["surplus_fund_amount"] = pdf_surplus

        # 6. Click first row and wait for Case tab to fully load
        first_row = page.locator(f"{RESULTS_ROWS}:first-child")
        if first_row.count() > 0:
            print("[scraper]   -> Opening case detail ...")
            _jitter(0.8, 2.0)

            box = first_row.bounding_box()
            if box:
                x = box["x"] + box["width"] * random.uniform(0.3, 0.7)
                y = box["y"] + box["height"] * random.uniform(0.3, 0.7)
                page.mouse.move(x, y, steps=random.randint(8, 20))
                _jitter(0.2, 0.5)
                page.mouse.click(x, y)
            else:
                first_row.click()

            page.wait_for_selector("#active_case_id", state="attached", timeout=30_000)

            print("[scraper]   -> Waiting for summary data to load ...")
            loaded = _wait_for_content(page, "#divSummaryRow1", timeout=30_000)
            if not loaded:
                print("[scraper]   -> WARNING: Summary data may not have loaded fully.")

            _wait_for_content(page, "#tblSummaryAdditionalInfo", timeout=30_000)

            page.wait_for_load_state("networkidle")
            _jitter(1.5, 3.0)
            print("[scraper]   -> Detail page loaded.")

            detail_html = page.content()
            detail_data = self.parser.parse_detail(detail_html)
            record.update(detail_data)
            parcel = record.get("parcel_number")
            defendant = record.get("defendant_name")
            print(f"[scraper]   -> Parcel number  : {parcel or 'NOT FOUND'}")
            print(f"[scraper]   -> Defendant name : {defendant or 'NOT FOUND'}")

            # 7. Click Service tab and wait for address to load
            print("[scraper]   -> Clicking Service tab ...")
            _jitter(0.8, 1.5)
            _human_click(page, "#menu_CI_Service")

            print("[scraper]   -> Waiting for Service data to load ...")
            loaded = _wait_for_content(page, "#tblServiceBody", timeout=30_000)
            if not loaded:
                print("[scraper]   -> WARNING: Service data may not have loaded fully.")

            page.wait_for_load_state("networkidle")
            _jitter(1.0, 2.0)
            print("[scraper]   -> Service tab loaded.")

            service_html = page.content()
            service_data = self.parser.parse_detail(service_html)
            record.update(service_data)
            address = record.get("address")
            print(f"[scraper]   -> Address        : {address or 'NOT FOUND'}")

            # 8. Search parcel using the existing parcel tab from the driver
            parcel_number = record.get("parcel_number")
            if parcel_number:
                parcel_number = _normalize_parcel_number(parcel_number)
                print(f"[scraper]   -> Searching parcel: {parcel_number} ...")
                parcel_url = self.config.get("parcel_search_url", "")
                parcel_page = self.driver.parcel_page

                current_url = parcel_page.url or ""
                if "mcrealestate.org" not in current_url:
                    print(
                        "[scraper]   -> Parcel tab not on correct URL, navigating ..."
                    )
                    parcel_page.goto(parcel_url, wait_until="networkidle")
                    _jitter(1.5, 3.0)
                else:
                    print(f"[scraper]   -> Reusing existing parcel tab: {current_url}")
                    _jitter(0.8, 1.5)

                # Type parcel number into the search input
                _human_type(parcel_page, "#inpParid", parcel_number)
                _jitter(0.8, 1.5)

                parcel_page.keyboard.press("Enter")
                parcel_page.wait_for_load_state("networkidle")
                _jitter(1.5, 3.0)
                print("[scraper]   -> Parcel search complete.")

                # 8b. Wait for #searchResults table to appear, then click the first data row
                print("[scraper]   -> Waiting for parcel search results table ...")
                try:
                    parcel_page.wait_for_selector(
                        "#searchResults tbody tr",
                        state="visible",
                        timeout=20_000,
                    )
                    _jitter(0.8, 1.5)
                    _random_mouse_wander(parcel_page)

                    first_result = parcel_page.locator("#searchResults tbody tr").first
                    if first_result.count() > 0:
                        print("[scraper]   -> Clicking first parcel result row ...")
                        box = first_result.bounding_box()
                        if box:
                            x = box["x"] + box["width"] * random.uniform(0.3, 0.7)
                            y = box["y"] + box["height"] * random.uniform(0.3, 0.7)
                            parcel_page.mouse.move(x, y, steps=random.randint(8, 20))
                            _jitter(0.2, 0.5)
                            parcel_page.mouse.click(x, y)
                        else:
                            first_result.click()

                        parcel_page.wait_for_load_state("networkidle")
                        _jitter(1.5, 3.0)
                        print("[scraper]   -> Parcel detail page loaded.")

                        # 8c. Extract mailing address and latest sale price from detail page
                        print("[scraper]   -> Extracting parcel detail data ...")
                        try:
                            _wait_for_content(parcel_page, "#Mailing", timeout=20_000)
                            _wait_for_content(parcel_page, "#Sales", timeout=20_000)
                            _jitter(0.5, 1.0)

                            parcel_data = self.parser.parse_parcel_detail(
                                parcel_page.content()
                            )
                            record.update(
                                {k: v for k, v in parcel_data.items() if v is not None}
                            )

                            print(
                                f"[scraper]   -> Mailing address  : {parcel_data.get('mailing_address') or 'NOT FOUND'}"
                            )
                            print(
                                f"[scraper]   -> Latest sale date  : {parcel_data.get('latest_sale_date') or 'NOT FOUND'}"
                            )
                            print(
                                f"[scraper]   -> Latest sale price : {parcel_data.get('latest_sale_price') or 'NOT FOUND'}"
                            )

                        except Exception as e:
                            print(
                                f"[scraper]   -> WARNING: Could not extract parcel detail data: {e}"
                            )

                        finally:
                            print(
                                "[scraper]   -> Returning parcel tab to search page ..."
                            )
                            try:
                                parcel_page.goto(parcel_url, wait_until="networkidle")
                                _jitter(1.0, 2.0)
                                print("[scraper]   -> Parcel tab reset to search page.")
                            except Exception as nav_err:
                                print(
                                    f"[scraper]   -> WARNING: Could not reset parcel tab: {nav_err}"
                                )

                    else:
                        print(
                            "[scraper]   -> WARNING: No rows found in #searchResults table."
                        )

                except Exception as e:
                    print(
                        f"[scraper]   -> WARNING: Could not click parcel result row: {e}"
                    )

            # Print full summary before moving to next case
            print("[scraper]   ------- RECORD SUMMARY -------")
            print(
                f"[scraper]   -> Case number    : {record.get('case_number') or case_number}"
            )
            print(
                f"[scraper]   -> Excess funds   : {record.get('surplus_fund_amount') or 'NOT FOUND'}"
            )
            print(
                f"[scraper]   -> Parcel number  : {record.get('parcel_number') or 'NOT FOUND'}"
            )
            print(
                f"[scraper]   -> Defendant name : {record.get('defendant_name') or 'NOT FOUND'}"
            )
            print(f"[scraper]   -> Address        : {address or 'NOT FOUND'}")
            print(
                f"[scraper]   -> Mailing address: {record.get('mailing_address') or 'NOT FOUND'}"
            )
            print(
                f"[scraper]   -> Latest sale    : {record.get('latest_sale_date') or 'NOT FOUND'} — {record.get('latest_sale_price') or 'NOT FOUND'}"
            )
            print("[scraper]   ----------------------------")

        if not record.get("case_number"):
            record["case_number"] = case_number

        return record
