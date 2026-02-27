class MontgomeryALSerializer:
    def serialize(self, data):
        """
        Formats parsed PDF data into the MettaWatt standard schema.
        """
        formatted_data = []
        for item in data.get("items", []):
            # Basic cleaning to ensure data is "print-ready"
            amount = item.get("tax_decree", "0.00")
            if amount:
                amount = amount.replace("$", "").replace(",", "").strip()

            formatted_data.append(
                {
                    "county_id": "AL-MONTGOMERY",
                    "parcel_id": str(item.get("parcel_id", "")).strip(),
                    "owner_of_record": str(item.get("owner_name", "")).strip(),
                    "amount_due": amount,
                    "property_address": str(item.get("property_address", "")).strip(),
                    "status": "Potential Surplus",
                }
            )
        return formatted_data
