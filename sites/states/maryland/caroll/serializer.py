"""Serializer for Carroll County data to backend format"""

class CarollSerializer:
    """Convert normalized data to backend schema"""

    def serialize(self, data):
        """Transform to backend API format"""
        return {
            'county': 'caroll',
            'state': 'maryland',
            'items': data.get('items', [])
        }
