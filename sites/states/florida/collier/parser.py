from core.base.parser import BaseParser
import re


class CollierParser(BaseParser):
    """Parse Collier County excess proceeds PDF text"""
    
    def parse(self, pdf_text):
        """Parse extracted PDF text into structured data"""
        items = []
        lines = pdf_text.split('\n')
        
        # Find where the data table starts
        data_start_idx = 0
        for i, line in enumerate(lines):
            if 'Sale Date' in line and 'TDA #' in line:
                data_start_idx = i + 1
                break
        
        # Process each line
        for i in range(data_start_idx, len(lines)):
            line = lines[i].strip()
            
            # Skip empty lines
            if not line:
                continue
            
            # Stop at footer
            if 'Abbreviated list provided' in line or line.startswith('$ '):
                break
            
            # Check if line starts with a date (new record)
            if re.match(r'^\d{2}/\d{2}/\d{4}', line):
                # Split the line into components
                parts = line.split()
                
                if len(parts) < 3:
                    continue
                
                # Extract sale date and TDA number
                sale_date = parts[0]
                tda_number = parts[1]
                
                # Extract unclaimed surplus (has $ sign)
                unclaimed_surplus = ''
                for part in parts:
                    if '$' in part:
                        # Get the full currency value (may span multiple parts)
                        idx = parts.index(part)
                        unclaimed_surplus = part
                        # Check if next part is part of the amount
                        if idx + 1 < len(parts) and re.match(r'[\d,]+\.\d{2}', parts[idx + 1]):
                            unclaimed_surplus += ' ' + parts[idx + 1]
                        unclaimed_surplus = unclaimed_surplus.replace(' ', '')
                        break
                
                # Find all dates in the line (sale date + deadline)
                dates = re.findall(r'\d{2}/\d{2}/\d{4}', line)
                deadline_120_days = dates[1] if len(dates) > 1 else ''
                
                # Extract the rest as combined text (will parse in post-processing if needed)
                # Remove dates, TDA, and surplus to get remaining info
                remaining = line
                for date in dates:
                    remaining = remaining.replace(date, '', 1)
                remaining = remaining.replace(tda_number, '', 1)
                if unclaimed_surplus:
                    remaining = remaining.replace(unclaimed_surplus, '', 1)
                
                # Clean up remaining text
                remaining = re.sub(r'\s+', ' ', remaining).strip()
                
                # Try to extract property ID (11 digits)
                property_id = ''
                property_id_match = re.search(r'\b\d{11}\b', remaining)
                if property_id_match:
                    property_id = property_id_match.group(0)
                    # Split remaining at property ID
                    parts_split = remaining.split(property_id)
                    owner_address = parts_split[0].strip() if parts_split else remaining
                    legal_desc = parts_split[1].strip() if len(parts_split) > 1 else ''
                else:
                    owner_address = remaining
                    legal_desc = ''
                
                item = {
                    'sale_date': sale_date,
                    'tda_number': tda_number,
                    'unclaimed_surplus': unclaimed_surplus,
                    'deadline_120_days': deadline_120_days,
                    'owner_and_address': owner_address,
                    'property_id': property_id,
                    'legal_description': legal_desc
                }
                
                items.append(item)
        
        return {
            'items': items,
            'metadata': {
                'source': 'Collier County Clerk',
                'county': 'collier',
                'state': 'florida',
                'total_records': len(items)
            }
        }