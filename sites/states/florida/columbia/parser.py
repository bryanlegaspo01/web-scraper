from datetime import datetime, timezone
from .selectors import Selectors
from bs4 import BeautifulSoup
from core.logger import get_logger

logger = get_logger("columbia_parser")


class ColumbiaParser:
    """Parser for Columbia County Unclaimed Tax Deed Funds"""

    EXPECTED_COLUMNS = 6

    @staticmethod
    def parse_table(soup: BeautifulSoup, source_url: str) -> list[dict[str, str]]:
        """
        Parse HTML table and return list of dicts.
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
            if (
                len(cols) < ColumbiaParser.EXPECTED_COLUMNS
            ):  # skip rows with insufficient data
                continue
            cols_text = [col.get_text(strip=True) for col in cols]
            record = {
                "Certificate Number": cols_text[0],
                "Parcel ID": cols_text[1],
                "Case Number": cols_text[2],
                "Unclaimed Amount": cols_text[3],
                "One Year Mark": cols_text[4],
                "Owner Name / Address": cols_text[5],
                "County": "Columbia",
                "State": "FL",
                "Source URL": source_url,
                "scraped_at": scraped_at,
            }
            records.append(record)

        logger.info("Parsed %d rows from %s", len(records), source_url)
        return records
