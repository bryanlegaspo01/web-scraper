"""Parser for Los Angeles County data"""
from core.base.parser import BaseParser

class LosAngelesParser(BaseParser):
    """Parse LA County HTML to normalized format"""

    def parse(self, html):
        """Parse HTML and return normalized dict"""
        return {
            'items': [],
            'metadata': {}
        }
