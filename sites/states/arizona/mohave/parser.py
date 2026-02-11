"""Parser for Mohave County data"""
from core.base.parser import BaseParser

class MohaveParser(BaseParser):
    """Parse Mohave County data to normalized format"""

    def parse(self, data):
        """
        Parse scraped data and return normalized dict
        Since scraper already extracts structured data, 
        we mainly validate and normalize here
        """
        items = []
        
        for item in data:
            normalized_item = {
                'case_number': item.get('case_number', ''),
                'trustor': item.get('trustor', ''),
                'deposit_date': item.get('deposit_date', ''),
                'deposit_amount': self._parse_amount(item.get('deposit_amount', '')),
                'current_balance': self._parse_amount(item.get('current_balance', ''))
            }
            items.append(normalized_item)
        
        return {
            'items': items,
            'metadata': {
                'total_count': len(items),
                'source': 'mohave_county_excess_proceeds'
            }
        }
    
    def _parse_amount(self, amount_str):
        """
        Parse amount string to float
        Example: '$1,234.56' -> 1234.56
        """
        if not amount_str:
            return 0.0
        
        # Remove currency symbols and commas
        clean_str = amount_str.replace('$', '').replace(',', '').strip()
        
        try:
            return float(clean_str)
        except ValueError:
            return 0.0
