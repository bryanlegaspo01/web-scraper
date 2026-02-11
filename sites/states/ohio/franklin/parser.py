"""Parser for Franklin County Unclaimed Sales Proceeds data"""
import logging
from datetime import datetime
from bs4 import BeautifulSoup

from core.base.parser import BaseParser
from .selectors import Selectors


class FranklinParser(BaseParser):
    """Parse Franklin County HTML to normalized format"""
    
    def __init__(self):
        """Initialize the parser"""
        self.logger = logging.getLogger(__name__)

    def parse(self, html):
        """
        Parse HTML and return normalized dict
        
        Args:
            html (str): Raw HTML page source
            
        Returns:
            dict: Normalized data with 'items' and 'metadata'
        """
        if not html:
            self.logger.error("No HTML content provided")
            return {'items': [], 'metadata': {}}

        soup = BeautifulSoup(html, 'lxml')
        self.logger.info("HTML content loaded into parser")
        
        # Extract records from table
        records = self._extract_excess_funds(soup)
        
        # Calculate metadata
        metadata = self._generate_metadata(records)
        
        return {
            'items': records,
            'metadata': metadata
        }

    def _extract_excess_funds(self, soup):
        """
        Extract excess funds records from Franklin County table
        
        Args:
            soup: BeautifulSoup object
            
        Returns:
            list: List of dictionaries containing excess funds data
        """
        records = []
        
        # Find all tables
        tables = soup.find_all(Selectors.TABLE)
        
        if not tables:
            self.logger.error("No tables found on the page")
            return []
        
        # Find the data table (look for table with CASE NUMBER header)
        data_table = self._find_data_table(tables)
        
        if not data_table:
            self.logger.warning("Could not find the excess funds table, using first table")
            data_table = tables[0]
        
        # Find all table rows
        rows = data_table.find_all(Selectors.TABLE_ROWS)
        self.logger.info(f"Found {len(rows)} rows in table")
        
        # Filter for data rows (rows with td elements)
        data_rows = [row for row in rows if row.find_all(Selectors.TABLE_CELLS)]
        self.logger.info(f"Processing {len(data_rows)} data rows")
        
        # Parse each data row
        for row in data_rows:
            record = self._parse_row(row)
            if record:
                records.append(record)
        
        self.logger.info(f"Successfully extracted {len(records)} records")
        return records

    def _find_data_table(self, tables):
        """
        Find the table containing excess funds data
        
        Args:
            tables: List of table elements
            
        Returns:
            Table element or None
        """
        for table in tables:
            headers = table.find_all(Selectors.TABLE_HEADERS) or table.find_all(Selectors.TABLE_CELLS)
            if headers and any('CASE NUMBER' in str(h).upper() for h in headers):
                return table
        return None

    def _parse_row(self, row):
        """
        Parse a single table row into a record
        
        Args:
            row: BeautifulSoup row element
            
        Returns:
            dict: Parsed record or None if invalid
        """
        try:
            cells = row.find_all(Selectors.TABLE_CELLS)
            
            # Skip rows without enough data
            if len(cells) < Selectors.MIN_COLUMNS:
                return None
            
            # Extract data from cells
            case_number = self._clean_text(cells[Selectors.COL_CASE_NUMBER].get_text())
            plaintiff = self._clean_text(cells[Selectors.COL_PLAINTIFF].get_text())
            defendant = self._clean_text(cells[Selectors.COL_DEFENDANT].get_text())
            address = self._clean_text(cells[Selectors.COL_ADDRESS].get_text())
            city_state_zip = self._clean_text(cells[Selectors.COL_CITY_STATE_ZIP].get_text())
            amount = self._clean_text(cells[Selectors.COL_AMOUNT].get_text())
            
            # Parse city, state, zip from combined field
            city, state, zip_code = self._parse_city_state_zip(city_state_zip)
            
            record = {
                'case_number': case_number,
                'plaintiff': plaintiff,
                'defendant': defendant,
                'address': address,
                'city': city,
                'state': state,
                'zip_code': zip_code,
                'city_state_zip_raw': city_state_zip,
                'amount': amount,
                'scraped_at': datetime.now().isoformat()
            }
            
            return record
            
        except Exception as e:
            self.logger.error(f"Error parsing row: {str(e)}")
            return None

    def _parse_city_state_zip(self, combined_text):
        """
        Parse city, state, and zip from combined text
        
        Args:
            combined_text (str): Text like "COLUMBUS, OH 43229"
        
        Returns:
            tuple: (city, state, zip_code)
        """
        try:
            # Pattern: "CITY, STATE ZIP"
            parts = combined_text.split(',')
            if len(parts) >= 2:
                city = parts[0].strip()
                state_zip = parts[1].strip().split()
                if len(state_zip) >= 2:
                    state = state_zip[0].strip()
                    zip_code = state_zip[1].strip()
                    return city, state, zip_code
                elif len(state_zip) == 1:
                    # Only state, no zip
                    return city, state_zip[0].strip(), ""
            
            # If parsing fails, return raw value and empty strings
            return combined_text, "", ""
        except Exception:
            return combined_text, "", ""

    def _clean_text(self, text):
        """
        Clean and normalize text data
        
        Args:
            text (str): Raw text to clean
        
        Returns:
            str: Cleaned text
        """
        if not text:
            return ""
        
        # Remove extra whitespace
        cleaned = " ".join(text.split())
        
        # Remove leading/trailing whitespace
        cleaned = cleaned.strip()
        
        return cleaned

    def _generate_metadata(self, records):
        """
        Generate metadata about the scraped data
        
        Args:
            records (list): List of parsed records
            
        Returns:
            dict: Metadata
        """
        try:
            total_amount = 0
            for record in records:
                amount_str = record.get('amount', '').replace('$', '').replace(',', '')
                if amount_str:
                    total_amount += float(amount_str)
            
            average_amount = total_amount / len(records) if records else 0
            
            return {
                'total_records': len(records),
                'total_amount': total_amount,
                'average_amount': average_amount,
                'scraped_at': datetime.now().isoformat()
            }
        except Exception as e:
            self.logger.error(f"Error generating metadata: {str(e)}")
            return {
                'total_records': len(records),
                'scraped_at': datetime.now().isoformat()
            }
