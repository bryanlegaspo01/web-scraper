"""Polk County surplus funds HTML parser"""
from core.base.parser import BaseParser
from bs4 import BeautifulSoup
from .css_selectors import Selectors
import re

class Parser(BaseParser):
    """Parser for Polk County surplus funds HTML"""
    
    def parse(self, html):
        """Parse HTML table to structured data"""
        soup = BeautifulSoup(html, 'html.parser')
        items = []
        
        # Find the data table
        table = soup.select_one(Selectors.DATA_TABLE)
        if not table:
            print("Warning: No table found on page")
            return {'items': items}
        
        # Get all rows (skip header row)
        rows = table.select(Selectors.TABLE_ROWS)
        
        # Determine if first row is header
        has_header = False
        if rows and rows[0].select(Selectors.TABLE_HEADERS):
            has_header = True
            rows = rows[1:]  # Skip header row
        
        # Parse each data row
        for row in rows:
            cells = row.select(Selectors.TABLE_CELLS)
            
            # Skip empty rows or rows without enough cells
            if len(cells) < 6:
                continue
            
            # Extract data from cells (adjust indices based on actual column order)
            try:
                item = {
                    'sale_date': self._clean_text(cells[0].get_text()),
                    'tax_deed_number': self._clean_text(cells[1].get_text()),
                    'certificate_number': self._clean_text(cells[2].get_text()),
                    'amount_available': self._parse_currency(cells[3].get_text()),
                    'previous_owner': self._clean_text(cells[4].get_text()),
                    'property_id': self._clean_text(cells[5].get_text())
                }
                items.append(item)
            except Exception as e:
                print(f"Error parsing row: {e}")
                continue
        
        return {'items': items}
    
    def _clean_text(self, text):
        """Clean and normalize text"""
        return text.strip() if text else ""
    
    def _parse_currency(self, text):
        """Parse currency string to float"""
        # Remove $, commas, and whitespace
        cleaned = re.sub(r'[$,\s]', '', text)
        try:
            return float(cleaned)
        except ValueError:
            return 0.0
