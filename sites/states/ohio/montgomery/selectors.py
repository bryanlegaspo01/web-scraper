import re


class Selectors:
    """Regex patterns for parsing Montgomery County PDF data"""
    
    # Pattern to match parcel IDs (usually numeric with dashes or spaces)
    PARCEL_ID_PATTERN = r'^\d+[\d\-\s]*'
    
    # Pattern for currency amounts
    CURRENCY_PATTERN = r'\$\s*[\d,]+\.\d{2}'
    
    @staticmethod
    def is_parcel_id(text):
        """Check if text looks like a parcel ID"""
        return bool(re.match(r'^\d+', text.strip()))
    
    @staticmethod
    def parse_currency(text):
        """Extract currency value from text"""
        match = re.search(r'\$\s*([\d,]+\.\d{2})', text)
        if match:
            return match.group(0).strip()
        return ""