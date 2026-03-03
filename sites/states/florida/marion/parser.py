import re

class MarionParser:
    PARCEL_PATTERN = re.compile(r'\b\d{4}-\d{3}-\d{3}\b')

    @classmethod
    def extract_parcel(cls, text):
        """Return parcel number if matched."""
        if not text:
            return None
        match = cls.PARCEL_PATTERN.search(text)
        return match.group(0) if match else None

    @staticmethod
    def clean_text(value):
        if not value:
            return None
        return " ".join(value.split()).strip()

    def build_record(self,
                     sale_number=None,
                     sale_date=None,
                     tax_number=None,
                     parcel_number=None,
                     current_balance=None,
                     owner_name=None):
        """Return standardized record dictionary"""
        return {
            "sale_number": self.clean_text(sale_number),
            "sale_date": self.clean_text(sale_date),
            "tax_number": self.clean_text(tax_number),
            "parcel_number": self.extract_parcel(parcel_number),
            "current_balance": self.clean_text(current_balance),
            "owner_name": self.clean_text(owner_name),
        }
