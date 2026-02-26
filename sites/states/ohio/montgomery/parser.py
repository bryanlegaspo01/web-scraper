import re
from datetime import datetime
from bs4 import BeautifulSoup
from core.base.parser import BaseParser
from sites.states.ohio.montgomery.selectors import (
    COL_CASE_NUMBER,
    COL_CASE_TYPE,
    COL_DEFENDANT,
    COL_PLAINTIFF,
    COL_STATUS,
    RESULTS_ROWS,
)   

_SALE_DATE_RE = re.compile(r"^\d{2}-[A-Z]{3}-\d{2,4}$", re.IGNORECASE)


class MontgomeryParser(BaseParser):

    # ------------------------------------------------------------------
    # Court search results
    # ------------------------------------------------------------------

    def parse(self, html: str) -> list[dict]:
        # Extract all result rows from the search results table.

        soup = BeautifulSoup(html, "lxml")
        rows = soup.select(RESULTS_ROWS)
        records = []
        for row in rows:
            cells = row.find_all("td")
            if not cells:
                continue
            record = {
                "case_number":         _cell(cells, COL_CASE_NUMBER),
                "case_type":           _cell(cells, COL_CASE_TYPE),
                "plaintiff":           _cell(cells, COL_PLAINTIFF),
                "owner_name":          _cell(cells, COL_DEFENDANT),  
                "case_status":         _cell(cells, COL_STATUS),
                "address":             None,
                "surplus_fund_amount": None,
                "sale_amount":         None,
                "contact_information": None,
            }
            records.append(record)
        return records

    def parse_first_row(self, html: str) -> dict | None:
        """Return only the first result row dict, or None if no results."""
        records = self.parse(html)
        return records[0] if records else None

    # ------------------------------------------------------------------
    # Court case detail page
    # ------------------------------------------------------------------

    def parse_detail(self, html: str) -> dict:
        # Extract fields from the case detail page.

        soup = BeautifulSoup(html, "lxml")
        detail: dict = {}

        row1_div = soup.find("div", id="divSummaryRow1")
        if row1_div:
            for row in row1_div.find_all("tr"):
                cells = row.find_all("td")
                if len(cells) >= 2:
                    label = cells[0].get_text(strip=True).upper()
                    value = cells[1].get_text(strip=True) or None
                    if label == "DEFENDANT":
                        detail["defendant_name"] = value
                        break

        tbody = soup.find("tbody", id="tblSummaryAdditionalInfo")
        if tbody:
            for row in tbody.find_all("tr"):
                cells = row.find_all("td")
                if len(cells) >= 2:
                    label = cells[0].get_text(strip=True).upper()
                    value = cells[1].get_text(strip=True) or None
                    if label == "PARCEL NUMBER":
                        detail["parcel_number"] = value

        service_tbody = soup.find("tbody", id="tblServiceBody")
        if service_tbody:
            for div in service_tbody.find_all("div"):
                text = div.get_text(strip=True)
                if "Address" in text and len(text) < 20:
                    value_div = div.find_next_sibling("div")
                    if value_div:
                        parts = [t.strip() for t in value_div.stripped_strings]
                        address = ", ".join(p for p in parts if p) or None
                        if address:
                            detail["address"] = address
                            break

        return detail

    # ------------------------------------------------------------------
    # Parcel detail page (mcrealestate.org)
    # ------------------------------------------------------------------

    def parse_parcel_detail(self, html: str) -> dict:
        # Extract mailing address and latest sale from the parcel detail page.

        soup = BeautifulSoup(html, "html.parser")
        result: dict = {
            "mailing_address":   None,
            "latest_sale_date":  None,
            "latest_sale_price": None,
        }

        # --- Mailing Address ---
        mailing_table = soup.find("table", id="Mailing")
        if mailing_table:
            for tr in mailing_table.find_all("tr"):
                tds = tr.find_all("td")
                if len(tds) >= 2 and "Mailing Address" in tds[0].get_text(strip=True):
                    result["mailing_address"] = " ".join(
                        tds[1].get_text(separator=" ").split()
                    )
                    break

        # --- Latest Sale ---
        latest_date_obj = None
        sales_table = soup.find("table", id="Sales")
        if sales_table:
            for tr in sales_table.find_all("tr"):
                tds = tr.find_all("td")
                if not tds:
                    continue
                date_text = tds[0].get_text(strip=True)
                if not _SALE_DATE_RE.match(date_text):
                    continue
                price_text = tds[1].get_text(strip=True) if len(tds) > 1 else None
                # Try 4-digit year first, fall back to 2-digit
                try:
                    try:
                        date_obj = datetime.strptime(date_text.upper(), "%d-%b-%Y")
                    except ValueError:
                        date_obj = datetime.strptime(date_text.upper(), "%d-%b-%y")
                except ValueError:
                    continue
                if latest_date_obj is None or date_obj > latest_date_obj:
                    latest_date_obj = date_obj
                    result["latest_sale_date"] = date_text
                    result["latest_sale_price"] = price_text

        return result


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------

def _cell(cells, index: int) -> str | None:
    """Safely retrieve stripped text from a table cell by index."""
    if index < len(cells):
        text = cells[index].get_text(strip=True)
        return text if text else None
    return None