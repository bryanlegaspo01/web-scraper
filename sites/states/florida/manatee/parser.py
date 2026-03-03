from bs4 import BeautifulSoup
from .selectors import Selectors


class ManateeParser:
    """Parse the Manatee County unclaimed-funds static HTML table."""

    def parse(self, html):
        soup = BeautifulSoup(html, "html.parser")
        rows = soup.select(Selectors.ROWS)

        items = []
        for row in rows:
            cells = row.find_all("td")
            if len(cells) < 5:
                continue

            case_number_cell = row.select_one(Selectors.CASE_NUMBER)
            if not case_number_cell:
                continue

            case_number_text = case_number_cell.get_text(strip=True)
            if not case_number_text:
                continue

            sale_date_cell = row.select_one(Selectors.SALE_DATE)
            property_owner_cell = row.select_one(Selectors.PROPERTY_OWNER)
            surplus_funds_cell = row.select_one(Selectors.SURPLUS_FUNDS)

            items.append(
                {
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
                }
            )

        return {
            "items": items,
            "metadata": {
                "source": "Manatee County Clerk",
                "county": "manatee",
                "state": "florida",
                "total_records": len(items),
            },
        }
