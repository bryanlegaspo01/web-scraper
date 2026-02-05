"""Serializer for Franklin County data to backend format"""
import logging
from datetime import datetime


class FranklinSerializer:
    """Convert normalized data to backend schema"""

    def __init__(self):
        """Initialize the serializer"""
        self.logger = logging.getLogger(__name__)

    def serialize(self, data):
        """
        Transform to backend API format
        
        Args:
            data (dict): Normalized data from parser with 'items' and 'metadata'
            
        Returns:
            dict: Data formatted for backend API
        """
        try:
            items = data.get('items', [])
            metadata = data.get('metadata', {})
            
            # Format items for backend
            serialized_items = [self._serialize_item(item) for item in items]
            
            return {
                'source': {
                    'county': 'franklin',
                    'state': 'ohio',
                    'url': 'https://clerk.franklincountyohio.gov/pubrecords/Unclaimed-Sales-Proceeds',
                    'scraped_at': datetime.now().isoformat()
                },
                'metadata': {
                    'total_records': metadata.get('total_records', len(items)),
                    'total_amount': metadata.get('total_amount', 0),
                    'average_amount': metadata.get('average_amount', 0)
                },
                'items': serialized_items
            }
        except Exception as e:
            self.logger.exception("Error serializing data")
            return {
                'source': {
                    'county': 'franklin',
                    'state': 'ohio',
                    'url': 'https://clerk.franklincountyohio.gov/pubrecords/Unclaimed-Sales-Proceeds',
                    'scraped_at': datetime.now().isoformat(),
                    'error': str(e)
                },
                'metadata': {
                    'total_records': 0,
                    'total_amount': 0,
                    'average_amount': 0
                },
                'items': []
            }

    def _serialize_item(self, item):
        """
        Serialize a single item to backend format
        
        Args:
            item (dict): Single record from parser
            
        Returns:
            dict: Formatted item
        """
        return {
            'case_number': item.get('case_number', ''),
            'parties': {
                'plaintiff': item.get('plaintiff', ''),
                'defendant': item.get('defendant', '')
            },
            'location': {
                'address': item.get('address', ''),
                'city': item.get('city', ''),
                'state': item.get('state', ''),
                'zip_code': item.get('zip_code', ''),
                'full_location': item.get('city_state_zip_raw', '')
            },
            'financial': {
                'amount': item.get('amount', ''),
                'amount_numeric': self._parse_amount(item.get('amount', ''))
            },
            'metadata': {
                'scraped_at': item.get('scraped_at', datetime.now().isoformat())
            }
        }

    def _parse_amount(self, amount_str):
        """
        Parse amount string to numeric value
        
        Args:
            amount_str (str): Amount string like "$1,234.56"
            
        Returns:
            float: Numeric amount or 0.0 if parsing fails
        """
        try:
            cleaned = amount_str.replace('$', '').replace(',', '').strip()
            return float(cleaned) if cleaned else 0.0
        except (ValueError, AttributeError):
            return 0.0