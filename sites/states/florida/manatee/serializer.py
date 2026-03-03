class ManateeSerializer:
    """Serialize fully enriched records to the backend output schema."""

    FIELDS = [
        # Phase 1 — static scrape
        "case_number",
        "sale_date",
        "property_owner",
        "surplus_funds",
        # Phase 2 — RealTDM
        "parcel_id",
        "enrichment_status",
        # Phase 3 — PAO (final output)
        "situs_address",
        "sale_price",
        "pao_status",
    ]

    def serialize(self, data):
        items = [
            {field: item.get(field, "") for field in self.FIELDS}
            for item in data.get("items", [])
        ]
        return {
            "county":   "manatee",
            "state":    "florida",
            "source":   "Manatee County Clerk",
            "items":    items,
            "metadata": data.get("metadata", {}),
        }
