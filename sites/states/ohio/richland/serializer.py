"""Richland County serializer - formats parsed data for output"""

from typing import Dict, List, Any
from datetime import datetime


class Serializer:
    def serialize(self, data: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "county": "richland",
            "state": "ohio",
            "source": "qPublic - Richland County",
            "scraped_at": datetime.now().isoformat(),
            "record_count": len(data.get("items", [])),
            "items": data.get("items", []),
            "metadata": data.get("metadata", {}),
        }

    def to_csv_format(self, items: List[Dict[str, Any]]) -> List[Dict[str, str]]:
        return [
            {
                "Parcel ID": r.get("parcel_id", ""),
                "Address": r.get("address", ""),
                "Sale Date": r.get("sale_date", ""),
                "Sale Price": r.get("sale_price", ""),
                "Parcel Class": r.get("parcel_class", ""),
            }
            for r in items
        ]
