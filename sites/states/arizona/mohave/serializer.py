"""Serializer for Mohave County data to backend format"""


class MohaveSerializer:
    """Convert normalized data to backend schema"""

    def serialize(self, data):
        """Transform to backend API format"""
        return {
            "county": "mohave",
            "state": "arizona",
            "total_count": data.get("metadata", {}).get("total_count", 0),
            "items": data.get("items", []),
        }
