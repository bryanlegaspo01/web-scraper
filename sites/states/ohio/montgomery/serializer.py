class MontgomerySerializer:
    def serialize(self, parsed_data):
        items = parsed_data.get("items", [])
        metadata = parsed_data.get("metadata", {})

        return {
            "county": "montgomery",
            "state": "ohio",
            "source": metadata.get("source"),
            "items": items,
            "metadata": metadata
        }