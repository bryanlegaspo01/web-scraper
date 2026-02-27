"""Serializer for Carroll County data to backend format"""


class CarrollSerializer:
    """Convert normalized data to backend schema"""

    def serialize(self, data):
        """Transform to backend API format"""
        return {
            "county": "carroll",
            "state": "maryland",
            "items": data.get("items", []),
        }
