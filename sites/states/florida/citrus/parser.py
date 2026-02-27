"""Parser for Citrus County data.

The scraper now returns a list of dicts (one per case) extracted directly
from the detail pages, so the parser's job is simply to validate / clean
each record rather than parse raw HTML rows.
"""

from core.base.parser import BaseParser


class CitrusParser(BaseParser):
    def parse(self, records):
        """
        Parameters
        ----------
        records : list[dict]
            Each dict comes from CitrusScraper and contains the keys:
            case_number, parcel_id, legal_description, applicant_names,
            property_owners, property_address, surplus.

        Returns
        -------
        dict with 'items' and 'metadata' keys.
        """
        if not records:
            return {
                "items": [],
                "metadata": {
                    "total_records": 0,
                    "source": "citrus_county_surplus_funds",
                },
            }

        items = []
        for raw in records:
            try:
                cleaned = self._clean_record(raw)
                if cleaned:
                    items.append(cleaned)
            except Exception as exc:
                self.logger.warning(f"Error cleaning record: {exc}")
                continue

        return {
            "items": items,
            "metadata": {
                "total_records": len(items),
                "source": "citrus_county_surplus_funds",
            },
        }

    # ------------------------------------------------------------------ #
    # Internal helpers
    # ------------------------------------------------------------------ #

    def _clean_record(self, raw):
        """Validate and normalise a single detail dict."""
        case_number = self._clean_text(raw.get("case_number", ""))

        # Skip records that look empty or invalid
        if not case_number:
            return None

        return {
            "case_number": case_number,
            "parcel_id": self._clean_text(raw.get("parcel_id", "")),
            "legal_description": self._clean_text(raw.get("legal_description", "")),
            "applicant_names": self._clean_text(raw.get("applicant_names", "")),
            "property_owners": self._clean_text(raw.get("property_owners", "")),
            "property_address": self._clean_text(raw.get("property_address", "")),
            "surplus": self._clean_currency(raw.get("surplus", "")),
            "sale_price": self._clean_currency(raw.get("high_bid", "")),
        }

    @staticmethod
    def _clean_text(value):
        return (value or "").strip()

    @staticmethod
    def _clean_currency(value):
        return (value or "").replace("$", "").replace(",", "").strip()
