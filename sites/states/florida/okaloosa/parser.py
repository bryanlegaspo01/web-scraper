"""Parser for Okaloosa County data normalization"""

from typing import Dict, List, Any
import re
from datetime import datetime


class Parser:
    """
    Parse and normalize raw scraped data into standardized format
    """
    
    def __init__(self):
        self.required_fields = [
            'parcel_id',
            'owner_name',
            'property_address'
        ]
    
    def parse(self, raw_data: List[Dict[str, str]]) -> List[Dict[str, Any]]:
        """
        Parse list of raw scraped records into normalized format
        
        Args:
            raw_data: List of dicts from scraper
            
        Returns:
            List of normalized parcel records
        """
        parsed_records = []
        
        for record in raw_data:
            try:
                parsed = self._parse_record(record)
                if parsed:
                    parsed_records.append(parsed)
            except Exception as e:
                print(f"Error parsing record {record.get('parcel_id', 'unknown')}: {e}")
                continue
        
        return parsed_records
    
    def _parse_record(self, record: Dict[str, str]) -> Dict[str, Any]:
        """Parse single record"""
        
        # Basic fields
        parsed = {
            'parcel_id': self._clean_parcel_id(record.get('parcel_id', '')),
            'owner_name': self._clean_text(record.get('owner_name', '')),
            'property_address': self._clean_address(record.get('property_address', '')),
            'property_city': self._extract_city(record),
            'property_state': 'FL',
            'property_zip': self._extract_zip(record),
            'county': 'Okaloosa',
            'source_url': record.get('source_url', record.get('detail_url', '')),
        }
        
        # Financial fields
        parsed['assessed_value'] = self._parse_currency(record.get('assessed_value', ''))
        parsed['surplus_amount'] = self._parse_currency(record.get('surplus_amount', record.get('surplus', '')))
        parsed['tax_amount'] = self._parse_currency(record.get('tax_amount', record.get('taxes', '')))
        
        # Date fields
        parsed['sale_date'] = self._parse_date(record.get('sale_date', record.get('date', '')))
        parsed['claim_deadline'] = self._parse_date(record.get('claim_deadline', record.get('deadline', '')))
        
        # Status and case information
        parsed['status'] = self._clean_text(record.get('status', 'Unknown'))
        parsed['case_number'] = self._clean_text(record.get('case_number', record.get('case_no', '')))
        
        # Contact information
        parsed['contact_phone'] = self._clean_phone(record.get('phone', record.get('contact_phone', '')))
        parsed['contact_email'] = self._clean_text(record.get('email', record.get('contact_email', '')))
        
        # Metadata
        parsed['scraped_at'] = datetime.now().isoformat()
        parsed['raw_data'] = record  # Keep original data for reference
        
        return parsed
    
    def _clean_parcel_id(self, text: str) -> str:
        """Clean and standardize parcel ID"""
        if not text:
            return ''
        # Remove extra spaces and standardize format
        return re.sub(r'\s+', ' ', text.strip())
    
    def _clean_text(self, text: str) -> str:
        """Clean general text fields"""
        if not text:
            return ''
        # Remove extra whitespace
        return re.sub(r'\s+', ' ', text.strip())
    
    def _clean_address(self, address: str) -> str:
        """Clean address field"""
        if not address:
            return ''
        # Standardize address format
        address = re.sub(r'\s+', ' ', address.strip())
        # Remove trailing commas
        address = address.rstrip(',')
        return address
    
    def _extract_city(self, record: Dict[str, str]) -> str:
        """Extract city from various fields"""
        # Try explicit city field first
        if 'city' in record:
            return self._clean_text(record['city'])
        
        # Try to extract from address
        address = record.get('property_address', '')
        if ',' in address:
            parts = address.split(',')
            if len(parts) >= 2:
                return parts[-2].strip()
        
        return ''
    
    def _extract_zip(self, record: Dict[str, str]) -> str:
        """Extract ZIP code from various fields"""
        # Try explicit zip field
        if 'zip' in record or 'zip_code' in record:
            return self._clean_text(record.get('zip', record.get('zip_code', '')))
        
        # Try to extract from address
        address = record.get('property_address', '')
        zip_match = re.search(r'\b\d{5}(?:-\d{4})?\b', address)
        if zip_match:
            return zip_match.group(0)
        
        return ''
    
    def _parse_currency(self, value: str) -> float:
        """Parse currency string to float"""
        if not value:
            return 0.0
        
        # Remove currency symbols and commas
        cleaned = re.sub(r'[$,]', '', str(value))
        
        try:
            return float(cleaned)
        except ValueError:
            return 0.0
    
    def _parse_date(self, date_str: str) -> str:
        """Parse date string to ISO format"""
        if not date_str:
            return ''
        
        # Try common date formats
        formats = [
            '%m/%d/%Y',
            '%m-%d-%Y',
            '%Y-%m-%d',
            '%b %d, %Y',
            '%B %d, %Y',
        ]
        
        for fmt in formats:
            try:
                dt = datetime.strptime(date_str.strip(), fmt)
                return dt.date().isoformat()
            except ValueError:
                continue
        
        # If no format matches, return original
        return date_str
    
    def _clean_phone(self, phone: str) -> str:
        """Clean and format phone number"""
        if not phone:
            return ''
        
        # Extract only digits
        digits = re.sub(r'\D', '', phone)
        
        # Format as (XXX) XXX-XXXX if 10 digits
        if len(digits) == 10:
            return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
        
        return phone
    
    def validate(self, record: Dict[str, Any]) -> bool:
        """
        Validate that record has required fields
        
        Args:
            record: Parsed record
            
        Returns:
            True if valid, False otherwise
        """
        for field in self.required_fields:
            if not record.get(field):
                return False
        return True