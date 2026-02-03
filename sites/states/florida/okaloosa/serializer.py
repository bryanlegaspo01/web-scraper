"""Serializer for converting parsed data to backend API format"""

from typing import Dict, List, Any
from datetime import datetime


class Serializer:
    """
    Convert normalized data to backend API format
    (For now, this is a simple pass-through since we're not connecting to backend yet)
    """
    
    def serialize(self, data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Serialize parsed data to backend format
        
        Args:
            data: List of parsed records from Parser
            
        Returns:
            Dict in backend API format
        """
        return {
            'source': 'okaloosa_county_fl',
            'scraped_at': datetime.now().isoformat(),
            'record_count': len(data),
            'records': [self._serialize_record(record) for record in data]
        }
    
    def _serialize_record(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """
        Serialize individual record
        Remove internal fields and format for backend
        """
        # Create clean record without raw_data for API submission
        serialized = {
            'parcel_id': record.get('parcel_id'),
            'owner': {
                'name': record.get('owner_name'),
            },
            'property': {
                'address': record.get('property_address'),
                'city': record.get('property_city'),
                'state': record.get('property_state'),
                'zip': record.get('property_zip'),
                'county': record.get('county'),
            },
            'financial': {
                'assessed_value': record.get('assessed_value'),
                'surplus_amount': record.get('surplus_amount'),
                'tax_amount': record.get('tax_amount'),
            },
            'case': {
                'case_number': record.get('case_number'),
                'status': record.get('status'),
                'sale_date': record.get('sale_date'),
                'claim_deadline': record.get('claim_deadline'),
            },
            'contact': {
                'phone': record.get('contact_phone'),
                'email': record.get('contact_email'),
            },
            'metadata': {
                'source_url': record.get('source_url'),
                'scraped_at': record.get('scraped_at'),
            }
        }
        
        return serialized
    
    def to_csv_format(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Convert to flat CSV-friendly format
        
        Args:
            data: List of parsed records
            
        Returns:
            List of flat dicts suitable for CSV export
        """
        csv_records = []
        
        for record in data:
            flat_record = {
                'Parcel ID': record.get('parcel_id', ''),
                'Owner Name': record.get('owner_name', ''),
                'Property Address': record.get('property_address', ''),
                'City': record.get('property_city', ''),
                'State': record.get('property_state', ''),
                'ZIP': record.get('property_zip', ''),
                'County': record.get('county', ''),
                'Assessed Value': record.get('assessed_value', ''),
                'Surplus Amount': record.get('surplus_amount', ''),
                'Tax Amount': record.get('tax_amount', ''),
                'Case Number': record.get('case_number', ''),
                'Status': record.get('status', ''),
                'Sale Date': record.get('sale_date', ''),
                'Claim Deadline': record.get('claim_deadline', ''),
                'Contact Phone': record.get('contact_phone', ''),
                'Contact Email': record.get('contact_email', ''),
                'Source URL': record.get('source_url', ''),
                'Scraped At': record.get('scraped_at', ''),
            }
            csv_records.append(flat_record)
        
        return csv_records