class CollierSerializer:
    """Serialize Collier County excess proceeds data for backend"""

    def serialize(self, parsed_data):
        items = parsed_data.get("items", [])
        metadata = parsed_data.get("metadata", {})

        serialized_items = []
        for item in items:
            serialized_items.append(
                {
                    # --- PDF fields ---
                    "sale_date": item.get("sale_date", ""),
                    "unclaimed_surplus": item.get("unclaimed_surplus", ""),
                    "legal_titleholder": item.get("legal_titleholder", ""),
                    "property_id": item.get("property_id", ""),
                    # --- Appraiser enrichment fields (separated) ---
                    "owner_name": item.get("owner_name", ""),
                    "owner_address": item.get("owner_address", ""),
                    "latest_sale_price": item.get("latest_sale_price", ""),
                }
            )

        return {
            "county": "collier",
            "state": "florida",
            "source": metadata.get("source", "Collier County Clerk"),
            "items": serialized_items,
            "metadata": {
                "source": metadata.get("source", "Collier County Clerk"),
                "county": metadata.get("county", "collier"),
                "state": metadata.get("state", "florida"),
                "total_records": metadata.get("total_records", len(serialized_items)),
            },
        }
