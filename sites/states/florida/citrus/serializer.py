"""Serializer for Citrus County data to backend format."""


class CitrusSerializer:
    """Convert normalised parser output to the final backend schema."""

    def serialize(self, data):
        items = data.get("items", [])
        metadata = data.get("metadata", {})

        formatted_items = []
        for item in items:
            formatted_items.append(
                {
                    "county": "citrus",
                    "state": "florida",
                    "source": "citrus_county_clerk",
                    "case_number": item.get("case_number", ""),
                    "parcel_id": item.get("parcel_id", ""),
                    "legal_description": item.get("legal_description", ""),
                    "applicant_names": item.get("applicant_names", ""),
                    "property_owners": item.get("property_owners", ""),
                    "property_address": item.get("property_address", ""),
                    "surplus": item.get("surplus", ""),
                    "sale_price": item.get("sale_price", ""),
                }
            )

        return {
            "county": "citrus",
            "state": "florida",
            "items": formatted_items,
            "metadata": {
                "total_records": metadata.get("total_records", len(formatted_items)),
                "source": metadata.get("source", "citrus_county_surplus_funds"),
                "scrape_date": metadata.get("scrape_date"),
            },
        }
