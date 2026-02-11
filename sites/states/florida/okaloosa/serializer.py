from typing import List, Dict, Any
from datetime import datetime


class Serializer:
    def serialize(self, data: List[Dict[str, Any]]) -> Dict[str, Any]:
        return {
            'source': 'okaloosa_county_fl',
            'scraped_at': datetime.now().isoformat(),
            'record_count': len(data),
            'records': data
        }
    
    def to_csv_format(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        return [
            {
                'Tax Deed Number': r.get('tax_deed_number', ''),
                'Parcel': r.get('parcel', ''),
                'Sale Date': r.get('sale_date', ''),
                'Balance': r.get('balance', ''),
                'Advertised Owner': r.get('advertised_owner', ''),
                'Status': r.get('status', ''),
                'County': r.get('county', ''),
                'State': r.get('state', ''),
                'Scraped At': r.get('scraped_at', '')
            }
            for r in data
        ]