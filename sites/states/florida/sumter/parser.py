import pdfplumber
from datetime import datetime
from core.logger import get_logger

logger = get_logger("sumter_parser", log_file="logs/sumter_parser.log")

class SumterParser:

    def parse(self, pdf_bytes, source_url):
        logger.info("Parsing PDF started")
        rows = []

        try:
            with pdfplumber.open(pdf_bytes) as pdf:
                for page_num, page in enumerate(pdf.pages, start=1):
                    tables = page.extract_tables()
                    logger.info(f"Page {page_num}: {len(tables)} tables found")

                    for table_num, table in enumerate(tables, start=1):
                        for row_idx, row in enumerate(table[1:], start=1):
                            if not row:
                                continue
                            rows.append({
                                "property_owner_address": row[0],
                                "application_number": row[1],
                                "sale_date": row[2],
                                "amount_of_surplus": row[3],
                                "parcel_number": row[4],
                                "application_date": row[5],
                                "claims": row[6],
                                "source_url": source_url,
                                "scraped_at": datetime.utcnow().isoformat()
                            })
                        logger.info(f"Table {table_num} on page {page_num} processed")
            logger.info(f"Parsing finished. Total rows extracted: {len(rows)}")
            return rows
        except Exception as e:
            logger.exception("Failed to parse PDF")
            raise
