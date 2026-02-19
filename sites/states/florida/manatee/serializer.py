class ManateeSerializer:
    """Convert normalized data to backend schema"""
    
    def serialize(self, data):
        return {
            "county": "manatee",
            "state": "florida",
            "source": "Manatee County Clerk",
            "items": data.get("items", []),
            "metadata": data.get("metadata", {})
        }