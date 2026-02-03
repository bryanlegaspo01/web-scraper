"""Serializer for LA County data to backend format"""

class LosAngelesSerializer:
    """Convert normalized data to backend schema"""

    def serialize(self, data):
        """Transform to backend API format"""
        return {
            'county': 'los_angeles',
            'state': 'california',
            'items': data.get('items', [])
        }
