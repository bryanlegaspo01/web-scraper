"""Richland County parser - extracts surplus fund records from qPublic HTML"""

import logging
from core.base.parser import BaseParser
from bs4 import BeautifulSoup
from .selectors import Selectors


class Parser(BaseParser):
    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def parse(self, html):
        items = []

        # Split HTML by page breaks inserted during scraping
        pages = html.split("<!-- PAGE_BREAK -->")
        self.logger.info(f"Processing {len(pages)} page(s)")

        for page_num, page_html in enumerate(pages, 1):
            soup = BeautifulSoup(page_html, "lxml")

            # Try to find rows using selector
            rows = soup.select(Selectors.ROWS)

            # Fallback: search all tables if selector fails
            if not rows:
                all_tables = soup.find_all("table")
                for table in all_tables:
                    tbody_rows = table.select("tbody tr")
                    if tbody_rows:
                        rows.extend(tbody_rows)

            # Extract data from each table row
            for row in rows:
                # Skip detail/expanded rows
                if "footable-row-detail" in row.get("class", []):
                    continue

                cells = row.find_all("td")
                if len(cells) < 7:  # Skip rows without enough columns
                    continue

                # Extract parcel ID (required field)
                parcel_id_cell = row.select_one(Selectors.PARCEL_ID)
                parcel_id = (
                    parcel_id_cell.get_text(strip=True) if parcel_id_cell else ""
                )

                if not parcel_id:  # Skip rows without parcel ID
                    continue

                # Extract all property fields
                item = {
                    "parcel_id": parcel_id,
                    "address": row.select_one(Selectors.ADDRESS).get_text(strip=True)
                    if row.select_one(Selectors.ADDRESS)
                    else "",
                    "sale_date": row.select_one(Selectors.SALE_DATE).get_text(
                        strip=True
                    )
                    if row.select_one(Selectors.SALE_DATE)
                    else "",
                    "sale_price": row.select_one(Selectors.SALE_PRICE).get_text(
                        strip=True
                    )
                    if row.select_one(Selectors.SALE_PRICE)
                    else "",
                    "parcel_class": row.select_one(Selectors.PARCEL_CLASS).get_text(
                        strip=True
                    )
                    if row.select_one(Selectors.PARCEL_CLASS)
                    else "",
                }

                items.append(item)

        self.logger.info(f"Extracted {len(items)} records")

        # Return structured data with metadata
        return {
            "items": items,
            "metadata": {
                "source": "qPublic - Richland County",
                "county": "richland",
                "state": "ohio",
                "total_records": len(items),
            },
        }
