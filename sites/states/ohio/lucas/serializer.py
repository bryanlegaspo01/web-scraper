"""Serializer for Lucas County PDF-parsed data to backend format"""

import logging
from datetime import datetime


class LucasSerializer:
    """Convert normalized data to backend schema"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def serialize(self, data):
        try:
            items = data.get("items", [])
            metadata = data.get("metadata", {})

            serialized_items = [self._serialize_item(item) for item in items]

            # Calculate total amount from items if not in metadata
            amount_values = [
                v
                for v in (item.get("amount_numeric") for item in items)
                if isinstance(v, (int, float))
            ]
            total_amount = sum(amount_values)
            count_with_amount = len(amount_values)
            avg_amount = total_amount / count_with_amount if count_with_amount else 0.0
            return {
                "source": {
                    "county": "lucas",
                    "state": "ohio",
                    "url": "https://co.lucas.oh.us/m/newsflash/Home/",
                    "scraped_at": datetime.now().isoformat(),
                },
                "metadata": {
                    "total_records": metadata.get("total_records", len(items)),
                    "records_with_case_number": metadata.get(
                        "records_with_case_number", 0
                    ),
                    "records_with_amount": metadata.get(
                        "records_with_amount", count_with_amount
                    ),
                    "records_with_address": metadata.get("records_with_address", 0),
                    "total_amount": total_amount,
                    "average_amount": avg_amount,
                    "total_excess_funds": metadata.get(
                        "total_excess_funds", f"${total_amount:,.2f}"
                    ),
                    "average_excess_funds": metadata.get(
                        "average_excess_funds", f"${avg_amount:,.2f}"
                    ),
                },
                "items": serialized_items,
            }
        except Exception as e:
            self.logger.exception("Error serializing data")
            return {
                "source": {
                    "county": "lucas",
                    "state": "ohio",
                    "url": "https://co.lucas.oh.us/m/newsflash/Home/",
                    "scraped_at": datetime.now().isoformat(),
                    "error": str(e),
                },
                "metadata": {
                    "total_records": 0,
                    "total_amount": 0,
                    "average_amount": 0,
                },
                "items": [],
            }

    def _serialize_item(self, item):
        """Serialize a single item with all available fields"""
        # Get amount - prefer amount_numeric from parser, fallback to parsing amount string
        amount_numeric = item.get("amount_numeric", 0.0)
        if amount_numeric == 0.0 and "amount" in item:
            amount_numeric = self._parse_amount(item["amount"])

        serialized = {
            "case_number": item.get("case_number", ""),
            "plaintiff": item.get("plaintiff", ""),
            "defendant": item.get("defendant", ""),
            "property_address": item.get("property_address", ""),
            "judge": item.get("judge", ""),
            "raw": item.get("raw_text", ""),
            "financial": {
                "amount": item.get("amount", ""),
                "amount_numeric": amount_numeric,
            },
            "metadata": {
                "scraped_at": item.get("scraped_at", datetime.now().isoformat()),
                "record_number": item.get("record_number", 0),
                "county": item.get("county", "Lucas County"),
                "state": item.get("state", "Ohio"),
                "record_type": item.get("record_type", "excess_funds_notice"),
            },
        }

        # Add all_amounts if present (for debugging)
        if "all_amounts" in item:
            serialized["financial"]["all_amounts_found"] = item["all_amounts"]

        return serialized

    def _parse_amount(self, amount_str):
        """Parse amount string to float"""
        try:
            cleaned = (
                (amount_str or "")
                .replace("$", "")
                .replace(",", "")
                .replace("%", "")
                .strip()
            )
            return float(cleaned) if cleaned else 0.0
        except (ValueError, TypeError):
            return 0.0
