from core.base.parser import BaseParser
from core.exceptions import ParserException
import csv
from datetime import datetime


class Parser(BaseParser):
    def parse(self, scraped_data):
        """
        Parse 3 CSV strings into normalized items dict.

        Args:
            scraped_data: dict with keys 'affidavit_csv', 'state_deeded_csv', 'trustee_sale_csv'

        Returns:
            dict: {'items': [...], 'metadata': {...}}
        """
        try:
            items = []

            # Parse each CSV (skip affidavit as it's a PDF form, not actual data)
            # affidavit_items = self._parse_csv(scraped_data['affidavit_csv'], 'affidavit')

            state_deeded_items = self._parse_csv(
                scraped_data["state_deeded_csv"], "state_deeded"
            )
            trustee_sale_items = self._parse_csv(
                scraped_data["trustee_sale_csv"], "trustee_sale"
            )

            # Combine all items
            # items.extend(affidavit_items)
            items.extend(state_deeded_items)
            items.extend(trustee_sale_items)

            return {
                "items": items,
                "metadata": {
                    "county": "Yuma County",
                    "state": "Arizona",
                    "scrape_date": datetime.utcnow().isoformat(),
                    "documents_combined": 2,
                    "record_counts": {
                        # 'affidavit': len(affidavit_items),
                        "state_deeded": len(state_deeded_items),
                        "trustee_sale": len(trustee_sale_items),
                    },
                },
            }

        except Exception as e:
            raise ParserException(f"Failed to parse Yuma County CSVs: {str(e)}")

    def _parse_csv(self, csv_string, document_type):
        """
        Parse single CSV string into items list.

        Handles CSV files that may have title/header rows before the actual data rows.

        Returns:
            list of dicts with keys: sale_date, tax_deed_number, certificate_number, amount_available, previous_owner, property_id
        """
        items = []

        lines = [line.strip() for line in csv_string.splitlines()]

        # Skip empty lines
        lines = [line for line in lines if line]

        if not lines:
            print(f"[DEBUG] {document_type}: No content to parse")
            return []

        # Find the header row - look for a row that contains actual column names
        # Filter out title rows which typically have very few meaningful columns
        header_line_idx = None
        known_headers = {
            "PARCEL #",
            "HOME OWNER & ADDRESS",
            "CASE #",
            "ATTORNEY",
            "EXCESS AMOUNT",
            "LETTER DATE",
            "TR #",
            "CHECK #",
            "AMOUNT",
            "DATE",
            "AFFIDAVITDATE PD",
            "DEP TO ST",
            "AMOUNT PAID",
            "YEAR",
            "BALANCE",
        }

        for idx, line in enumerate(lines):
            # Parse CSV fields on this line
            try:
                test_reader = csv.reader([line])
                fields = list(test_reader)[0]
            except csv.Error:
                fields = [line]

            # Count how many fields match known headers
            fields_upper = [f.strip().upper() for f in fields if f.strip()]
            matching_headers = sum(
                1 for f in fields_upper if f in {h.upper() for h in known_headers}
            )

            # A header row should have at least 2-3 matching headers
            if matching_headers >= 2:
                header_line_idx = idx
                print(
                    f"[DEBUG] {document_type}: Found header at line {idx} with {matching_headers} matching columns"
                )
                break

        if header_line_idx is None:
            print(f"[DEBUG] {document_type}: No recognizable header row found")
            print(f"[DEBUG]   First 3 lines: {lines[:3]}")
            return []

        # Use the lines from header onwards
        csv_lines = lines[header_line_idx:]

        # Try to parse as CSV
        try:
            dialect = csv.Sniffer().sniff("\n".join(csv_lines[:5]))
        except csv.Error:
            dialect = "excel"

        # Parse CSV
        reader = csv.DictReader(csv_lines, dialect=dialect)

        if not reader.fieldnames:
            print(f"[DEBUG] {document_type}: Could not determine fieldnames")
            return []

        # DEBUG: Print actual column names
        print(f"[DEBUG] {document_type} CSV columns: {reader.fieldnames}")
        print(f"[DEBUG] Raw CSV content (first 500 chars):\n{csv_string[:500]}\n")

        available_columns = set(
            f.strip().upper() for f in (reader.fieldnames or []) if f and f.strip()
        )

        # Determine which format this is
        if "PARCEL #" in available_columns:
            print(f"[DEBUG] {document_type}: Using State Deeded format parsing\n")
            items = self._parse_state_deeded(reader)
        elif (
            "HOME OWNER & ADDRESS" in available_columns or "CASE #" in available_columns
        ):
            print(f"[DEBUG] {document_type}: Using Trustee Sale format parsing\n")
            items = self._parse_trustee_sale(reader)
        else:
            print(f"[DEBUG] {document_type}: Unknown format")
            print(f"[DEBUG]   Available columns: {available_columns}\n")
            return []

        return items

    def _parse_state_deeded(self, reader):
        """Parse State Deeded format CSV"""
        items = []
        for row in reader:
            # Normalize keys to uppercase for case-insensitive lookup
            row_upper = {k.strip().upper(): v for k, v in row.items() if k}

            # Skip empty rows
            if not any(row_upper.values()):
                continue

            # Skip if no parcel number
            if not row_upper.get("PARCEL #", "").strip():
                continue

            item = {
                "property_id": row_upper.get("PARCEL #", "").strip(),
                "sale_date": row_upper.get("LETTER DATE", "").strip() or "",
                "tax_deed_number": row_upper.get("TR #", "").strip() or "",
                "certificate_number": row_upper.get("CHECK #", "").strip() or "",
                "amount_available": row_upper.get("EXCESS AMOUNT", "0").strip() or "0",
                "previous_owner": row_upper.get("LAST OWNER OF RECORD", "").strip()
                or "",
            }
            items.append(item)
        return items

    def _parse_trustee_sale(self, reader):
        """Parse Trustee Sale format CSV"""
        items = []
        for row in reader:
            # Normalize keys to uppercase for case-insensitive lookup
            row_upper = {k.strip().upper(): v for k, v in row.items() if k}

            # Skip empty rows
            if not any(row_upper.values()):
                continue

            item = {
                "property_id": row_upper.get("CASE #", "").strip() or "",
                "sale_date": row_upper.get("DATE", "").strip() or "",
                "tax_deed_number": row_upper.get("TR #", "").strip() or "",
                "certificate_number": row_upper.get("CHECK#", "").strip() or "",
                "amount_available": row_upper.get("AMOUNT", "0").strip() or "0",
                "previous_owner": row_upper.get("HOME OWNER & ADDRESS", "").strip()
                or "",
            }
            items.append(item)
        return items
