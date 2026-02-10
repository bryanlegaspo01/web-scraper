import re


class Selectors:
    """Regex patterns for parsing Collier County PDF data"""
    
    # Date pattern: MM/DD/YYYY
    DATE_PATTERN = r'\d{2}/\d{2}/\d{4}'
    
    # TDA number pattern: 5 digits
    TDA_PATTERN = r'\d{5}'
    
    # Currency pattern: $X,XXX.XX
    CURRENCY_PATTERN = r'\$\s*[\d,]+\.\d{2}'
    
    @staticmethod
    def parse_currency(text):
        """Extract currency value from text"""
        match = re.search(r'\$\s*([\d,]+\.\d{2})', text)
        if match:
            return match.group(0).strip()
        return ""
    
    @staticmethod
    def is_date(text):
        """Check if text is a date"""
        return bool(re.match(r'^\d{2}/\d{2}/\d{4}$', text.strip()))
    
    @staticmethod
    def is_tda_number(text):
        """Check if text is a TDA number"""
        return bool(re.match(r'^\d{5}$', text.strip()))