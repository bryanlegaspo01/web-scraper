class ClarkSerializer:
    def serialize(self, data):
        return {
            "county": "clark",
            "state": "nevada",
            "parcel_id": data.get("parcel_id"),
            "prior_owner_treasurer": data.get("owner_name"),  # Clarified label
            "current_owner_assessor": data.get(
                "current_owner_assessor"
            ),  # Fixed key name
            "mailing_address": data.get("mailing_address"),
            "surplus_amount": data.get("surplus_amount"),
            "last_sale_price": data.get("last_sale_price"),
            "last_sale_date": data.get("last_sale_date"),
            "location": data.get("location"),
            "deed_date": data.get("deed_date"),
            "scraped_date": None,
        }
