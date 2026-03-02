import pdfplumber
from datetime import datetime
from core.logger import get_logger
import re

logger = get_logger("sumter_parser", log_file="logs/sumter_parser.log")


class SumterParser:
    def is_new_owner_line(self, text):
        text = text.strip()
        if not text:
            return False
        if text.lower().startswith("c/o"):
            return False
        if re.search(r"\d", text):
            return False
        return True

    def is_address_line(self, text):
        text = text.strip()
        if not text:
            return False
        # Looks like a street number or ZIP code
        if re.search(r"\d", text):
            return True
        if re.search(r"\b[A-Z]{2}\s?\d{5}(-\d{4})?\b", text):
            return True
        if "P.O." in text.upper() or "PO BOX" in text.upper():
            return True
        return False

    def is_care_of_line(self, text):
        return text.lower().startswith("c/o")

    def parse(self, pdf_bytes, source_url):
        logger.info("Parsing PDF started")
        rows = []
        try:
            with pdfplumber.open(pdf_bytes) as pdf:
                for page_num, page in enumerate(pdf.pages, start=1):
                    tables = page.extract_tables()
                    logger.info(f"Page {page_num}: {len(tables)} tables found")

                    for table_num, table in enumerate(tables, start=1):
                        current_record = None
                        # Strip all cells upfront
                        table = [
                            [(cell or "").strip() for cell in row] for row in table
                        ]

                        for row in table[1:]:  # skip headers
                            if not row or all(not cell for cell in row):
                                continue

                            first_cell = row[0]
                            parcel_cell = row[4] if len(row) > 4 else None

                            # Full record with parcel
                            if parcel_cell:
                                # If we already started a record but it doesn't yet have a parcel,
                                # update that existing record instead of creating a new one
                                if current_record and not current_record.get(
                                    "parcel_number"
                                ):
                                    current_record["parcel_number"] = parcel_cell
                                    current_record["application_number"] = (
                                        row[1] if len(row) > 1 else None
                                    )
                                    current_record["sale_date"] = (
                                        row[2] if len(row) > 2 else None
                                    )
                                    current_record["amount_of_surplus"] = (
                                        row[3] if len(row) > 3 else None
                                    )
                                    current_record["application_date"] = (
                                        row[5] if len(row) > 5 else None
                                    )
                                    current_record["claims"] = (
                                        row[6] if len(row) > 6 else ""
                                    )
                                else:
                                    # No usable current_record — create a fresh one
                                    current_record = {
                                        "property_owner_and_address": first_cell,
                                        "parcel_number": parcel_cell,
                                        "application_number": row[1]
                                        if len(row) > 1
                                        else None,
                                        "sale_date": row[2] if len(row) > 2 else None,
                                        "amount_of_surplus": row[3]
                                        if len(row) > 3
                                        else None,
                                        "application_date": row[5]
                                        if len(row) > 5
                                        else None,
                                        "claims": row[6] if len(row) > 6 else "",
                                        "source_url": source_url,
                                        "scraped_at": datetime.utcnow().isoformat(),
                                    }
                                    rows.append(current_record)

                            # Care-of line → append to owner info
                            elif current_record and self.is_care_of_line(first_cell):
                                current_record["property_owner_and_address"] += (
                                    " " + first_cell.strip()
                                )

                            # Address line → append to owner info
                            elif current_record and self.is_address_line(first_cell):
                                current_record["property_owner_and_address"] += (
                                    " " + first_cell.strip()
                                )

                        logger.info(f"Table {table_num} on page {page_num} processed")

            logger.info(f"Parsing finished. Total rows extracted: {len(rows)}")
            return rows

        except Exception:
            logger.exception("Failed to parse PDF")
            raise
