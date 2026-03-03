class Serializer:
    def serialize(self, parsed_data):
        """
        Transform parser output to final backend format.
        Validates each item against required fields.

        Args:
            parsed_data: dict from parser with 'items' and 'metadata'

        Returns:
            dict ready for JSON output / backend API
        """
        required_fields = [
            "sale_date",
            "tax_deed_number",
            "certificate_number",
            "amount_available",
            "previous_owner",
            "property_id",
        ]

        all_items = parsed_data.get("items", [])
        print(f"\n[SERIALIZER] Processing {len(all_items)} parsed items")

        validated_items = []
        for i, item in enumerate(all_items):
            # Check if all required fields are present
            has_all_fields = all(field in item for field in required_fields)

            # Check if at least property_id is non-empty (minimum validation)
            has_property_id = bool(item.get("property_id", "").strip())

            if has_all_fields:
                if i < 3:  # Show first few items for debugging
                    print(
                        f"  Item {i}: property_id='{item.get('property_id')}', has_property_id={has_property_id}"
                    )

                if has_property_id:
                    validated_items.append(item)

        print(
            f"[SERIALIZER] Validated {len(validated_items)} items with non-empty property_id\n"
        )

        return {
            "county": "Yuma County",
            "state": "Arizona",
            "scrape_date": parsed_data["metadata"]["scrape_date"],
            "items": validated_items,
            "metadata": parsed_data["metadata"],
        }
