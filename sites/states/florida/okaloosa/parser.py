from core.base.parser import BaseParser
from typing import Dict, Any
from datetime import datetime
import re


class Parser(BaseParser):
    def parse(self, html):
        if isinstance(html, list):
            return [self._parse_record(r) for r in html]
        return []

    def _parse_record(self, record: Dict[str, str]) -> Dict[str, Any]:
        return {
            "tax_deed_number": record.get("tax_deed_number", "").strip(),
            "parcel": record.get("parcel", "").strip(),
            "sale_date": self._parse_date(record.get("sale_date", "")),
            "balance": self._parse_currency(record.get("balance", "")),
            "advertised_owner": record.get("advertised_owner", "").strip(),
            "status": record.get("status", "").strip(),
            "county": "Okaloosa",
            "state": "FL",
            "scraped_at": datetime.now().isoformat(),
        }

    def _parse_currency(self, value: str) -> float:
        if not value:
            return 0.0
        cleaned = re.sub(r"[$,]", "", value)
        try:
            return float(cleaned)
        except ValueError:
            return 0.0

    def _parse_date(self, date_str: str) -> str:
        if not date_str:
            return ""
        formats = ["%m/%d/%Y", "%m-%d-%Y", "%Y-%m-%d"]
        for fmt in formats:
            try:
                return datetime.strptime(date_str.strip(), fmt).date().isoformat()
            except ValueError:
                continue
        return date_str
