import io
import requests
import pdfplumber
from core.base.parser import BaseParser
from core.logger import get_logger


class MontgomeryALParser(BaseParser):
    def __init__(self):
        super().__init__()
        self.logger = get_logger("alabama.montgomery.parser")

    def parse(self, pdf_url):
        self.logger.info(f"Processing PDF table data: {pdf_url}")

        try:
            response = requests.get(pdf_url, timeout=30)
            response.raise_for_status()

            items = []
            with pdfplumber.open(io.BytesIO(response.content)) as pdf:
                for page in pdf.pages:
                    table = page.extract_table()
                    if not table:
                        continue

                    # Based on your record, we shift the indexes to fix the mapping:
                    for row in table[1:]:
                        if len(row) >= 5:
                            items.append(
                                {
                                    "parcel_id": row[1],  # Parcel Number
                                    "owner_name": row[4],  # Owner Name
                                    "property_address": row[2],  # Street Address
                                    "tax_decree": row[3],  # Amount Due
                                }
                            )

            return {"items": items}

        except Exception as e:
            self.logger.error(f"PDF mapping failed: {str(e)}")
            return {"items": []}
