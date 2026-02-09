class ClarkSerializer:
    def serialize(self, data):
        return {
            "county": "clark",
            "state": "nevada",
            "parcel_id": data.get("parcel_id"),
            "owner_name": data.get("owner_name"),
            "surplus_amount": data.get("surplus_amount"),
            "deed_date": data.get("deed_date"),
            "scraped_date": None # Will be filled by run.py
        }