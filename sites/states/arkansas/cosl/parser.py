import pandas as pd
from bs4 import BeautifulSoup


class CoslParser:
    """Parse HTML for COSL pages"""

    def parse_excel_bytes(self, file_like) -> list[dict]:
        """
        Parse an Excel file (as a BytesIO object) into a list of row dicts using pandas.
        Adds 'foreclosure_type': 'Tax Lien' if a lien holder name is present,
        otherwise 'Other'.
        """
        df = pd.read_excel(file_like, dtype=str)

        # Normalize column names: lowercase + strip whitespace
        df.columns = [col.strip().lower() for col in df.columns]

        # Drop fully empty rows
        df.dropna(how="all", inplace=True)
        df.fillna("", inplace=True)

        rows = []
        for _, series in df.iterrows():
            entry = series.to_dict()

            # Determine foreclosure_type based on presence of a lien holder name
            lien = (
                entry.get("liens", "")
            ).strip()

            entry["foreclosure_type"] = "Tax Lien" if lien else "Tax Sale"
            rows.append(entry)

        return rows

    def parse_list_page(self, html):
        """Return list of rows as dicts from list page"""
        soup = BeautifulSoup(html, "html.parser")
        rows = []

        for row in soup.select("div.row.font-weight-bold"):
            cols = row.find_all("div", class_="col-sm")
            if len(cols) < 5:
                continue

            owner = cols[0].get_text(strip=True)
            parcel = cols[1].get_text(strip=True)
            county = cols[2].get_text(strip=True)
            amount = cols[3].get_text(strip=True)
            view_link = row.find("a", class_="btn-info")
            if view_link:
                view_link = view_link.get("href")

            rows.append(
                {
                    "owner": owner,
                    "parcel": parcel,
                    "county": county,
                    "amount": amount,
                    "view_link": view_link,
                }
            )
        return rows

    def parse_view_page(self, html):
        """Return details from the 'View' page"""
        soup = BeautifulSoup(html, "html.parser")
        data = {}

        dl = soup.find("dl", class_="row")
        if not dl:
            return data

        dt_tags = dl.find_all("dt")
        dd_tags = dl.find_all("dd")

        # map dt text to dd text
        mapping = {}
        for dt, dd in zip(dt_tags, dd_tags):
            key = dt.get_text(strip=True).lower()
            value = dd.get_text(strip=True)
            mapping[key] = value

        # fill in fields
        data["legal_description"] = mapping.get("legal description:", "")
        # owner_address is the <dd> where <dt> is empty
        data["owner_address"] = mapping.get("", "")
        data["deed"] = mapping.get("deed:", "")
        data["deed_date"] = mapping.get("deed date:", "")

        return data
