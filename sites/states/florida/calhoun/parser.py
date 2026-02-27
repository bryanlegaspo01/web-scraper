from bs4 import BeautifulSoup
from core.base.parser import BaseParser
from datetime import datetime, timezone
import logging


class CalhounParser(BaseParser):
    def parse(self, html):
        soup = BeautifulSoup(html, "html.parser")
        records = []

        cards = soup.select(".grid.border")
        logging.info(f"Found {len(cards)} records")

        scraped_at = datetime.now(timezone.utc).isoformat()

        for card in soup.select(".grid.border"):
            record = {
                "file_number": "",
                "certificate_number": "",
                "parcel_id": "",
                "owner": "",
                "sale_date": "",
                "balance": "",
                "unclaimed_date": "",
                "appraiser_url": "",
                "scraped_at": scraped_at,
            }

            for field in card.select("div[tabindex='0']"):
                label = field.find("label")
                value = field.find("strong")

                if not label or not value:
                    continue

                label_text = label.text.lower()
                v = value.text.strip()

                if "file" in label_text:
                    record["file_number"] = v
                elif "cert" in label_text:
                    record["certificate_number"] = v
                elif "parcel" in label_text:
                    record["parcel_id"] = v
                elif "owner" in label_text:
                    record["owner"] = v
                elif "sale" in label_text:
                    record["sale_date"] = v
                elif "balance" in label_text:
                    record["balance"] = v
                elif "unclaimed" in label_text:
                    record["unclaimed_date"] = v

            link = card.find("a")
            if link:
                record["appraiser_url"] = link.get("href", "")

            records.append(record)

        return records
