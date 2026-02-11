"""Parser for Carroll County data"""
from core.base.parser import BaseParser
from bs4 import BeautifulSoup

class CarrollParser(BaseParser):
    """Parse Carroll County HTML to normalized format"""

    def parse(self, html):
        """Parse HTML and return normalized dict"""
        soup = BeautifulSoup(html, 'html.parser')
        rows = soup.find_all('tr')
        
        items = []
        for i, row in enumerate(rows):
            cells = row.find_all('td')
            
            # The data table should have at least 20 columns based on the header.
            if len(cells) < 20:
                continue
            
            # Skip header row (if it contains 'Property ID' or similar)
            first_cell_text = cells[0].get_text(strip=True)
            if first_cell_text == "No." or "Property ID" in [c.get_text(strip=True) for c in cells]:
                continue

            property_id = cells[1].get_text(strip=True)
            
            # Skip rows with no property ID (empty rows or summary rows)
            if not property_id:
                continue

            item = {
                'property_id': property_id,
                'first_name': cells[5].get_text(strip=True),
                'last_name': cells[6].get_text(strip=True),
                'date_sold': cells[7].get_text(strip=True),
                'date_transferred': cells[8].get_text(strip=True),
                'bid': cells[9].get_text(strip=True),
                'deposit': cells[10].get_text(strip=True),
                'balance_owed': cells[11].get_text(strip=True),
                'premise': cells[14].get_text(strip=True),
                'legal_description': cells[15].get_text(strip=True),
                'current_owner': cells[16].get_text(strip=True),
                'comment': cells[19].get_text(strip=True)
            }
            items.append(item)

        return {
            'items': items,
            'metadata': {
                'total_count': len(items)
            }
        }
