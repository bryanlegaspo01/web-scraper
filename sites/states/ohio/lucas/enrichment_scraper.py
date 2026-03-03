"""
Lucas County Property Search Enrichment Scraper (Playwright)

Target: https://icare.co.lucas.oh.us/LucasCare/search/CommonSearch.aspx?mode=ADDRESS
        Lucas County Auditor AREIS (iasWorld Public Access)

CONFIRMED HTML STRUCTURE (from browser DevTools inspection):
  - Street # input:  id="inpNumber"  (NOT inpNo)
  - URL mode param:  mode=ADDRESS    (uppercase)
  - Results table:   id="searchResults", rows have class="SearchResults"
  - Row click:       onclick="javascript:selectSearchRow('../Datalets/Datalet.aspx?sIndex=0&idx=N')"
                     Rows are clicked directly — there is NO <a> tag inside cells.
  - Result columns:  Parcel ID | Assessor # | Owner Name | Parcel Address | Land Use
  - Direction field: select id="inpDir"   (unchanged)
  - Street Name:     input id="inpStreet" (unchanged)
  - Suffix:          select id="inpSuf"   (unchanged)
  - Search button:   input/button id containing "btSearch"

AREIS SEARCH STRATEGY (per official guide + testing):
  - Less is more: street name alone often finds results that a fully-specified
    address misses. Direction and Suffix frequently cause zero results.
  - Wildcard: asterisk (*) substitutes any string of characters.
  - After getting results, pick the row whose Parcel Address best matches
    the target street number.
"""

import re
import json
from pathlib import Path
from datetime import datetime, timezone

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

# ---------------------------------------------------------------------------
# Address component tables
# ---------------------------------------------------------------------------

DIRECTION_MAP = {
    "N": "N",
    "NORTH": "N",
    "S": "S",
    "SOUTH": "S",
    "E": "E",
    "EAST": "E",
    "W": "W",
    "WEST": "W",
    "NE": "NE",
    "NORTHEAST": "NE",
    "NW": "NW",
    "NORTHWEST": "NW",
    "SE": "SE",
    "SOUTHEAST": "SE",
    "SW": "SW",
    "SOUTHWEST": "SW",
}

SUFFIX_MAP = {
    "AVE": "AVE",
    "AVENUE": "AVE",
    "BLVD": "BLVD",
    "BOULEVARD": "BLVD",
    "CIR": "CIR",
    "CIRCLE": "CIR",
    "CT": "CT",
    "COURT": "CT",
    "DR": "DR",
    "DRIVE": "DR",
    "HWY": "HWY",
    "HIGHWAY": "HWY",
    "LN": "LN",
    "LANE": "LN",
    "PKWY": "PKWY",
    "PARKWAY": "PKWY",
    "PL": "PL",
    "PLACE": "PL",
    "RD": "RD",
    "ROAD": "RD",
    "SQ": "SQ",
    "SQUARE": "SQ",
    "ST": "ST",
    "STREET": "ST",
    "TER": "TER",
    "TERRACE": "TER",
    "TRL": "TRL",
    "TRAIL": "TRL",
    "WAY": "WAY",
}

_SUFFIX_PATTERN = re.compile(
    r"\b(" + "|".join(sorted(SUFFIX_MAP.keys(), key=len, reverse=True)) + r")\b\.?",
    re.IGNORECASE,
)
_DIRECTION_PATTERN = re.compile(
    r"^(N\.?E\.?|N\.?W\.?|S\.?E\.?|S\.?W\.?|N|S|E|W)\b\.?", re.IGNORECASE
)
_LUCAS_CITIES = [
    "Toledo",
    "Sylvania",
    "Holland",
    "Monclova",
    "Maumee",
    "Swanton",
    "Whitehouse",
    "Waterville",
    "Rossford",
    "Northwood",
    "Oregon",
    "Berkey",
    "Curtice",
    "Haskins",
    "Millbury",
]
_CITY_PATTERN = re.compile(
    r"(?:,\s*|\s+)(" + "|".join(re.escape(c) for c in _LUCAS_CITIES) + r")"
    r"\s*(?:,?\s*(?:OH|Ohio)\b|,?\s*\d{5}|$)",
    re.IGNORECASE,
)
_ZIP_PATTERN = re.compile(r"(?:,?\s*\d{5}(?:-\d{4})?)\s*$")


# ---------------------------------------------------------------------------
# Address parser
# ---------------------------------------------------------------------------


def parse_address(raw_address: str) -> dict:
    """Split a raw address string into AREIS form components."""
    addr = re.sub(r"\s+", " ", raw_address.strip())
    addr = _CITY_PATTERN.sub("", addr)
    addr = re.sub(r"\b(OH|Ohio)\b", "", addr, flags=re.IGNORECASE)
    addr = _ZIP_PATTERN.sub("", addr)
    addr = addr.strip(" ,")

    num_match = re.match(r"^(\d+(?:\s*1/2)?[A-Za-z]?)\s+", addr)
    if not num_match:
        return {
            "street_number": "",
            "direction": "",
            "street_name": addr,
            "suffix": "",
            "unit": "",
        }

    street_number = num_match.group(1).strip()
    remainder = addr[num_match.end() :]

    direction = ""
    dir_match = _DIRECTION_PATTERN.match(remainder)
    if dir_match:
        raw_dir = dir_match.group(1).upper().replace(".", "")
        direction = DIRECTION_MAP.get(raw_dir, "")
        remainder = remainder[dir_match.end() :].strip()

    suffix = ""
    suf_match = _SUFFIX_PATTERN.search(remainder)
    if suf_match:
        raw_suf = suf_match.group(1).upper().replace(".", "")
        suffix = SUFFIX_MAP.get(raw_suf, raw_suf)
        remainder = (
            remainder[: suf_match.start()] + remainder[suf_match.end() :]
        ).strip(" ,")

    return {
        "street_number": street_number,
        "direction": direction,
        "street_name": remainder.strip(" ,."),
        "suffix": suffix,
        "unit": "",
    }


# ---------------------------------------------------------------------------
# Main enricher class
# ---------------------------------------------------------------------------


class LucasPropertyEnricher:
    """
    Enrich excess-funds records with parcel number, sale amount, sale date
    by querying the Lucas County AREIS website using Playwright.
    """

    # Confirmed correct URL (uppercase ADDRESS)
    SEARCH_URL = (
        "https://icare.co.lucas.oh.us/LucasCare/search/CommonSearch.aspx?mode=ADDRESS"
    )

    PAGE_LOAD_TIMEOUT = 45_000
    FORM_WAIT_TIMEOUT = 30_000
    AJAX_WAIT_TIMEOUT = 25_000
    DETAIL_WAIT_TIMEOUT = 20_000

    def __init__(self, logger):
        self.logger = logger
        self._playwright = None
        self._browser = None
        self._context = None
        self._page = None

    # ------------------------------------------------------------------
    # Browser lifecycle
    # ------------------------------------------------------------------

    def start(self):
        self._playwright = sync_playwright().start()
        self._browser = self._playwright.chromium.launch(
            headless=False,
            slow_mo=100,
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        self._context = self._browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/121.0.0.0 Safari/537.36"
            ),
            viewport={"width": 1280, "height": 900},
        )
        self._page = self._context.new_page()
        self.logger.info("Playwright browser initialized (visible mode)")

    def stop(self):
        try:
            if self._browser:
                self._browser.close()
            if self._playwright:
                self._playwright.stop()
        except Exception:
            pass
        self.logger.info("Playwright browser closed")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def enrich_records(self, records: list) -> list:
        self.logger.info(f"Starting enrichment for {len(records)} records")
        enriched = []

        for i, record in enumerate(records, 1):
            address = record.get("property_address", "").strip()
            self.logger.info(f"Record {i}/{len(records)}: Searching for {address}")

            if not address:
                self.logger.warning("  Skipping — no address")
                record["enrichment_status"] = "skipped"
                enriched.append(record)
                continue

            try:
                data = self._search_with_fallbacks(address)
                if data:
                    record.update(data)
                    record["enrichment_status"] = "success"
                    self.logger.info(
                        f"  ✓ parcel={data.get('parcel_number', '?')}  "
                        f"amount={data.get('sale_amount', '?')}  "
                    )
                else:
                    record["enrichment_status"] = "not_found"
                    self.logger.warning(
                        "  ✗ No property data found after all strategies"
                    )
            except Exception as e:
                self.logger.error(f"  ✗ Unexpected error: {e}", exc_info=True)
                record["enrichment_status"] = "error"

            enriched.append(record)
            self._page.wait_for_timeout(500)

        success = sum(1 for r in enriched if r.get("enrichment_status") == "success")
        self.logger.info(
            f"Enrichment complete: {success}/{len(records)} records enriched"
        )
        return enriched

    # ------------------------------------------------------------------
    # Search strategies — ordered least-specific to most helps success rate
    # ------------------------------------------------------------------

    def _search_with_fallbacks(self, raw_address: str):
        p = parse_address(raw_address)
        self.logger.debug(f"  Parsed: {p}")
        num = p["street_number"]
        name = p["street_name"]
        dirn = p["direction"]
        suf = p["suffix"]

        # Strategy tuples: (street_number, direction, street_name, suffix)
        # Key insight: fewer fields = more results. Name-only is often the
        # most reliable starting point, then we filter by street number.
        strategies = [
            (num, dirn, name, suf),  # 1. full exact
            (num, "", name, suf),  # 2. drop direction
            (num, "", name, ""),  # 3. drop direction + suffix
            ("", "", name, ""),  # 4. street name only (best for broad match)
            (num, "", name + "*", ""),  # 5. num + wildcard name
            ("", "", name + "*", ""),  # 6. wildcard name only
        ]

        for idx, (s_num, s_dir, s_name, s_suf) in enumerate(strategies, 1):
            self.logger.debug(
                f"  Strategy {idx}: no={s_num!r} dir={s_dir!r} "
                f"name={s_name!r} suf={s_suf!r}"
            )
            result = self._search_once(s_num, s_dir, s_name, s_suf, target_number=num)
            if result:
                self.logger.debug(f"  Strategy {idx} succeeded")
                return result

        return None

    # ------------------------------------------------------------------
    # Single search attempt
    # ------------------------------------------------------------------

    def _search_once(
        self,
        street_number: str,
        direction: str,
        street_name: str,
        suffix: str,
        target_number: str = "",
    ):
        page = self._page

        # ── 1. Navigate ───────────────────────────────────────────────
        try:
            page.goto(
                self.SEARCH_URL,
                timeout=self.PAGE_LOAD_TIMEOUT,
                wait_until="networkidle",
            )
        except PlaywrightTimeoutError:
            try:
                page.wait_for_load_state("load", timeout=15_000)
            except PlaywrightTimeoutError:
                self.logger.warning("  Page navigation timed out")
                return None

        # ── 2. Wait for the Street # field (confirmed id="inpNumber") ─
        try:
            page.wait_for_selector(
                "#inpNumber", state="visible", timeout=self.FORM_WAIT_TIMEOUT
            )
        except PlaywrightTimeoutError:
            self.logger.warning("  Form not found after waiting")
            return None

        # ── 3. Fill the form ──────────────────────────────────────────
        try:
            # Clear and fill Street Number
            page.fill("#inpNumber", street_number or "")

            # Direction dropdown (blank = index 0)
            try:
                page.select_option("#inpDir", index=0)
                if direction:
                    try:
                        page.select_option("#inpDir", value=direction)
                    except Exception:
                        page.select_option("#inpDir", label=direction)
            except Exception:
                pass

            # Street Name
            page.fill("#inpStreet", street_name or "")

            # Suffix dropdown (blank = index 0)
            try:
                page.select_option("#inpSuf", index=0)
                if suffix:
                    try:
                        page.select_option("#inpSuf", value=suffix)
                    except Exception:
                        page.select_option("#inpSuf", label=suffix)
            except Exception:
                pass

        except Exception as e:
            self.logger.warning(f"  Form fill error: {e}")
            return None

        # ── 4. Submit (click Search button) ───────────────────────────
        try:
            # Button ID confirmed to contain "btSearch"; use ends-with selector
            btn = page.locator('[id$="btSearch"]').first
            btn.wait_for(state="visible", timeout=5_000)
            btn.click()
        except Exception as e:
            self.logger.warning(f"  Search button error: {e}")
            return None

        # ── 5. Wait for UpdatePanel AJAX to inject results ─────────────
        # The results table is id="searchResults"; rows have class="SearchResults"
        data_rows = self._wait_for_results()
        if not data_rows:
            return None

        # ── 6. Pick best matching row and click it ────────────────────
        # Rows have onclick="selectSearchRow('../Datalets/Datalet.aspx?...')"
        # There is NO <a> tag — the <tr> itself is clickable.
        target_row = self._pick_best_row(data_rows, target_number)
        if target_row is None:
            return None

        try:
            target_row.click(timeout=5_000)
        except PlaywrightTimeoutError:
            self.logger.warning("  Could not click result row")
            return None

        # ── 7. Wait for detail page ───────────────────────────────────
        try:
            page.wait_for_load_state("networkidle", timeout=self.DETAIL_WAIT_TIMEOUT)
        except PlaywrightTimeoutError:
            pass
        page.wait_for_timeout(1_000)

        return self._extract_property_details()

    # ------------------------------------------------------------------
    # Wait for AJAX results
    # ------------------------------------------------------------------

    def _wait_for_results(self):
        """
        Wait until #searchResults has visible rows with class SearchResults.
        Returns list of matching row Locators, or None.
        """
        page = self._page
        no_result_texts = [
            "no results",
            "not found",
            "no records",
            "0 results",
            "no matching",
            "no properties",
        ]

        # Wait for at least one SearchResults row to appear
        try:
            page.wait_for_selector(
                "#searchResults tr.SearchResults",
                state="visible",
                timeout=self.AJAX_WAIT_TIMEOUT,
            )
        except PlaywrightTimeoutError:
            # Check for explicit no-results message
            try:
                body = page.locator("body").inner_text(timeout=3_000).lower()
                if any(t in body for t in no_result_texts):
                    return None
            except Exception:
                pass
            return None

        # Check results container text for no-results message
        try:
            container_text = (
                page.locator("#searchResults").inner_text(timeout=3_000).lower()
            )
            if any(t in container_text for t in no_result_texts):
                return None
        except Exception:
            pass

        rows = page.locator("#searchResults tr.SearchResults").all()
        return rows if rows else None

    # ------------------------------------------------------------------
    # Pick best result row
    # ------------------------------------------------------------------

    def _pick_best_row(self, rows, target_number: str):
        """
        Results table columns: Parcel ID | Assessor # | Owner Name | Parcel Address | Land Use
        When multiple rows returned, find the one whose Parcel Address
        (column index 3) starts with the target street number.
        Falls back to first row.
        """
        if not rows:
            return None
        if not target_number:
            return rows[0]

        for row in rows:
            try:
                cells = row.locator("td").all()
                if len(cells) >= 4:
                    # Column 3 (0-indexed) = Parcel Address
                    addr_text = cells[3].inner_text(timeout=2_000).strip()
                    if addr_text.startswith(target_number):
                        return row
            except Exception:
                pass

        return rows[0]  # fallback

    # ------------------------------------------------------------------
    # Property detail page extraction
    # ------------------------------------------------------------------

    def _extract_property_details(self):
        details = {"parcel_number": "", "sale_amount": ""}
        try:
            details["parcel_number"] = self._extract_parcel_number()
            self._navigate_to_transfers()
            self._extract_sale_from_dom(details)
            if not details["sale_amount"]:
                self._extract_sale_from_source(details)
        except Exception as e:
            self.logger.error(f"  Detail extraction error: {e}", exc_info=True)
        return details if details["parcel_number"] else None

    def _extract_parcel_number(self) -> str:
        page = self._page

        # The Parcel ID was visible in column 0 of search results.
        # On the detail page it's typically in a header element.
        for selector in [
            '[id$="lblParcelId"]',
            '[id$="ParcelId"]',
            '[id*="parcelId"]',
            '[id*="ParcelID"]',
            '[id*="Parcel"]',
            '[id$="_header"]',
        ]:
            try:
                loc = page.locator(selector).first
                if loc.count() > 0:
                    val = loc.inner_text(timeout=2_000).strip()
                    m = re.search(r"(\d[\d\-]{4,}\d)", val)
                    if m:
                        return m.group(1)
            except Exception:
                pass

        # URL parid= param
        try:
            m = re.search(r"[?&]parid=([^&]+)", page.url, re.IGNORECASE)
            if m:
                return m.group(1).strip()
        except Exception:
            pass

        # Page title
        try:
            m = re.search(r"(\d{2,}[\d\-]+\d)", page.title())
            if m:
                return m.group(1)
        except Exception:
            pass

        # Full source scan
        try:
            src = page.content()
            m = re.search(
                r"(?:Parcel(?:\s*(?:Number|No\.?|ID|#))?|PIN)\s*[:\s>]+([0-9][0-9\-]{4,}[0-9])",
                src,
                re.IGNORECASE,
            )
            if m:
                return m.group(1).strip()
        except Exception:
            pass

        return ""

    def _navigate_to_transfers(self):
        """Click Transfers tab — contains sale date and amount per AREIS guide."""
        page = self._page
        try:
            link = page.get_by_role(
                "link", name=re.compile(r"transfer", re.IGNORECASE)
            ).first
            if link.count() > 0:
                link.click(timeout=6_000)
                try:
                    page.wait_for_load_state("networkidle", timeout=10_000)
                except PlaywrightTimeoutError:
                    pass
                page.wait_for_timeout(800)
        except Exception:
            pass

    def _extract_sale_from_dom(self, details: dict):
        page = self._page

        # Scan table rows for date/amount pairs
        try:
            rows = page.locator("table tr").all()
            for row in rows:
                try:
                    cells = [
                        c.inner_text(timeout=1_000).strip()
                        for c in row.locator("td").all()
                    ]
                except Exception:
                    continue
                if len(cells) < 2:
                    continue
                for i, cell in enumerate(cells):
                    if re.match(r"\d{1,2}/\d{1,2}/\d{4}", cell):
                        for j in range(i + 1, min(i + 6, len(cells))):
                            m = re.search(r"\$?([\d,]+\.\d{2})", cells[j])
                            if m:
                                amt = float(m.group(1).replace(",", ""))
                                if amt > 100:
                                    if not details["sale_amount"]:
                                        details["sale_amount"] = f"${m.group(1)}"
                                    return
        except Exception:
            pass

        # Label → sibling fallback
        for label, key in [
            ("Sale Price", "sale_amount"),
            ("Sale Amount", "sale_amount"),
            ("Transfer Price", "sale_amount"),
        ]:
            if details[key]:
                continue
            for xpath in [
                f"//*[contains(text(),'{label}')]/following-sibling::*[1]",
                f"//*[contains(text(),'{label}')]/following::td[1]",
            ]:
                try:
                    el = page.locator(f"xpath={xpath}").first
                    if el.count() > 0:
                        val = el.inner_text(timeout=1_000).strip()
                        if val:
                            details[key] = val
                            break
                except Exception:
                    pass

    def _extract_sale_from_source(self, details: dict):
        try:
            src = self._page.content()
            for m in re.finditer(
                r"(\d{1,2}/\d{1,2}/\d{4})(?:[^$\d]{0,120})\$([\d,]+\.\d{2})",
                src,
                re.DOTALL,
            ):
                amt = float(m.group(2).replace(",", ""))
                if amt > 100:
                    if not details["sale_amount"]:
                        details["sale_amount"] = f"${m.group(2)}"
                    return
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Standalone helper used by run_integrated.py
# ---------------------------------------------------------------------------


def enrich_lucas_data(input_json_path, output_json_path, logger):
    with open(input_json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    records = data.get("items", [])
    logger.info(f"Loaded {len(records)} records")

    enricher = LucasPropertyEnricher(logger=logger)
    enricher.start()

    try:
        enriched_records = enricher.enrich_records(records)
        data["items"] = enriched_records
        data["enrichment"] = {
            "enriched_at": datetime.now(timezone.utc).isoformat(),
            "source": "https://icare.co.lucas.oh.us/LucasCare/search/CommonSearch.aspx?mode=ADDRESS",
            "fields_added": ["parcel_number", "sale_amount"],
        }
        with open(output_json_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        logger.info(f"Enriched data saved to {output_json_path}")
    finally:
        enricher.stop()


if __name__ == "__main__":
    import sys
    from core.logger import get_logger

    logger = get_logger("ohio.lucas.enrichment")

    if len(sys.argv) < 2:
        print("Usage: python enrichment_scraper.py <input_json> [output_json]")
        sys.exit(1)

    input_path = Path(sys.argv[1])
    output_path = (
        Path(sys.argv[2])
        if len(sys.argv) > 2 and not sys.argv[2].startswith("--")
        else input_path.parent / f"{input_path.stem}_enriched.json"
    )
    enrich_lucas_data(input_path, output_path, logger)
