from core.base.parser import BaseParser
from bs4 import BeautifulSoup
from .selectors import Selectors


class ManateeParser(BaseParser):
    """Parse Manatee County unclaimed funds table"""

    def parse(self, html):
        soup = BeautifulSoup(html, "html.parser")

        # Find all table rows
        rows = soup.select(Selectors.ROWS)

        items = []
        for row in rows:
            # Skip empty rows or rows without proper data
            cells = row.find_all("td")
            if len(cells) < 7:
                continue

            # Extract case number
            case_number_cell = row.select_one(Selectors.CASE_NUMBER)
            if not case_number_cell:
                continue

            case_number_text = case_number_cell.get_text(strip=True)

            # Skip rows that don't have a case number
            if not case_number_text:
                continue

            # Extract all fields
            sale_date_cell = row.select_one(Selectors.SALE_DATE)
            property_owner_cell = row.select_one(Selectors.PROPERTY_OWNER)
            surplus_funds_cell = row.select_one(Selectors.SURPLUS_FUNDS)
            one_year_cell = row.select_one(Selectors.ONE_YEAR_FROM_SALE)

            item = {
                "case_number": case_number_text,
                "sale_date": sale_date_cell.get_text(strip=True)
                if sale_date_cell
                else "",
                "property_owner": property_owner_cell.get_text(strip=True)
                if property_owner_cell
                else "",
                "surplus_funds": surplus_funds_cell.get_text(strip=True)
                if surplus_funds_cell
                else "",
                "one_year_from_sale_date": one_year_cell.get_text(strip=True)
                if one_year_cell
                else "",
            }

            items.append(item)

        return {
            "items": items,
            "metadata": {
                "source": "Manatee County Clerk",
                "county": "manatee",
                "state": "florida",
                "total_records": len(items),
            },
        }
