import re
from core.base.parser import BaseParser  # import the base class


class MarionPDFParser(BaseParser):
    """Parser for Marion County Tax Deeds Surplus PDF"""

    ROW_REGEX = re.compile(
        r"^(\d+)\s+"  # Sale Number
        r"(\d{4}-\d{2}-\d{2})\s+"  # Sale Date
        r"(\d+)\s+"  # Tax Number
        r"([\d\-]+)\s+"  # Parcel Number
        r"\$\s?([\d,]+\.\d{2})"  # Current Balance
    )

    def parse(self, text: str) -> list[dict]:
        """Parse PDF text and return list of dicts"""
        records = []
        for line in text.splitlines():
            match = self.ROW_REGEX.match(line)
            if match:
                records.append(
                    {
                        "Sale Number": match.group(1),
                        "Sale Date": match.group(2),
                        "Tax Number": match.group(3),
                        "Parcel Number": match.group(4),
                        "Current Balance": f"${match.group(5)}",
                    }
                )
        return records
