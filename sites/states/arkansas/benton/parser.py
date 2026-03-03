import re
from datetime import datetime


class BentonParser:
    @staticmethod
    def clean_currency(amount_str):
        """Converts string currency '$ 1,200.00' to float 1200.00"""
        if not amount_str:
            return 0.0
        clean = re.sub(r"[^\d.]", "", amount_str)
        try:
            return float(clean)
        except ValueError:
            return 0.0

    @staticmethod
    def parse_date(date_str):
        """Standardizes date formats to YYYY-MM-DD"""
        try:
            # Assumes standard US format MM/DD/YYYY
            dt = datetime.strptime(date_str.strip(), "%m/%d/%Y")
            return dt.strftime("%Y-%m-%d")
        except (ValueError, AttributeError):
            return None

    @staticmethod
    def clean_owner_name(name_str):
        """Removes extra whitespace and uppercase"""
        if not name_str:
            return "Unknown"
        return " ".join(name_str.strip().upper().split())
