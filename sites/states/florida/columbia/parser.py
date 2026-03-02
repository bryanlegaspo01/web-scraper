from bs4 import BeautifulSoup
from core.logger import get_logger
from .selectors import Selectors
from datetime import datetime, timezone
import re

logger = get_logger("columbia_parser")


class ColumbiaParser:
    """Parser for Columbia County Unclaimed Tax Deed Funds"""

    EXPECTED_COLUMNS = 6

    @staticmethod
    def clean_currency(value: str) -> float:
        """Helper to convert currency string to float."""
        if not value:
            return 0.0
        clean_val = re.sub(r"[^\d.]", "", value)
        try:
            return float(clean_val)
        except ValueError:
            return 0.0

    @staticmethod
    def parse_table(soup: BeautifulSoup, source_url: str) -> list[dict[str, str]]:
        """
        Parse HTML table and return a list of dicts with surplus recovery fields.
        """
        table = soup.find("table", class_=Selectors.TABLE_CLASS)
        if not table:
            logger.warning("No table found with class: %s", Selectors.TABLE_CLASS)
            return []

        rows = table.find_all("tr")
        records = []
        scraped_at = datetime.now(timezone.utc).isoformat()

        for row in rows:
            cols = row.find_all("td")
            if len(cols) < ColumbiaParser.EXPECTED_COLUMNS:
                continue  # skip header or malformed rows

            cols_text = [col.get_text(strip=True) for col in cols]

            unclaimed_amount_str = cols_text[3]
            unclaimed_float = ColumbiaParser.clean_currency(unclaimed_amount_str)

            record = {
                "Certificate Number": cols_text[0],
                "Parcel ID": cols_text[1],
                "Case Number": cols_text[2],
                "Unclaimed Amount": unclaimed_amount_str,
                "Unclaimed Amount Float": unclaimed_float,
                "One Year Mark": cols_text[4],
                "Owner Name / Address": cols_text[5],
                "County": "Columbia",
                "State": "FL",
                "Source URL": source_url,
                "scraped_at": scraped_at,
                "Status": "High Priority" if unclaimed_float > 1000 else "Low Priority",
            }

            records.append(record)

        logger.info("Parsed %d rows from %s", len(records), source_url)
        return records

    @staticmethod
    def parse_property_appraiser_sale(history_rows: list, owner_name: str):
        """
        Parse Sales History table from Columbia Property Appraiser.

        Conditions:
        - Type = TAX DEED
        - Year = 2024, 2025, or 2026
        - Grantee matches Owner Name

        Returns:
        {
            "Sale Price": float,
            "Instrument": str,
            "Grantee": str
        }
        """

        VALID_YEARS = ["2024", "2025", "2026"]

        for row in history_rows:

            cols = row.find_all("td")
            if len(cols) < 8:
                continue

            type_text = cols[4].get_text(strip=True).upper()
            date_text = cols[1].get_text(strip=True)
            sale_text = cols[6].get_text(strip=True)
            ownership_text = cols[7].get_text(" ", strip=True).upper()

            # Extract grantee
            match = re.search(r"GRANTEE:\s*(.*)", ownership_text)
            grantee = match.group(1).strip() if match else ""

            # Check conditions
            if (
                type_text == "TAX DEED"
                and date_text[:4] in VALID_YEARS
                and grantee == owner_name.upper()
            ):

                sale_price = ColumbiaParser.clean_currency(sale_text)

                return {
                    "Sale Price": sale_price,
                    "Instrument": cols[0].get_text(strip=True),
                    "Grantee": grantee,
                }

        return {}