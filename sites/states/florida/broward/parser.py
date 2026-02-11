from bs4 import BeautifulSoup
from core.base.parser import BaseParser
import logging

logger = logging.getLogger(__name__)

class Parser(BaseParser):
    def parse(self, html_pages):
        """
        Parses a list of HTML strings (tables) and returns a list of dictionaries.
        """
        results = []
        
        for html in html_pages:
            soup = BeautifulSoup(html, 'html.parser')
            # The HTML passed is likely just the table, or the whole page if scraper returns page content.
            # My scraper returns table outerHTML, so soup should be the table.
            
            rows = soup.find_all('tr')
            
            # Skip header row (checking for th)
            for row in rows:
                cols = row.find_all('td')
                if not cols or len(cols) < 6:
                    continue
                
                # Extract text from columns
                # Indexes based on screenshot/HTML inspection:
                # 0: Tax Deed #
                # 1: Parcel #
                # 2: Homestead
                # 3: Sale Date
                # 4: Opening Bid
                # 5: Winning Bid
                # 6: Notes (optional, sometimes empty)
                
                try:
                    tax_deed = cols[0].get_text(strip=True)
                    parcel_id = cols[1].get_text(strip=True)
                    homestead = cols[2].get_text(strip=True)
                    sale_date = cols[3].get_text(strip=True)
                    opening_bid = cols[4].get_text(strip=True)
                    winning_bid = cols[5].get_text(strip=True)
                    notes = cols[6].get_text(strip=True) if len(cols) > 6 else ""
                    
                    # Clean currency
                    opening_bid = opening_bid.replace('$', '').replace(',', '')
                    winning_bid = winning_bid.replace('$', '').replace(',', '')
                    if winning_bid == '-': winning_bid = None
                    
                    # Calculate Surplus
                    surplus_funds = "0.00"
                    try:
                        opening_val = float(opening_bid) if opening_bid else 0.0
                        winning_val = float(winning_bid) if winning_bid else 0.0
                        
                        # Surplus is difference between winning bid and opening bid
                        # If no winning bid (None), surplus is 0
                        if winning_bid:
                            surplus = max(0.0, winning_val - opening_val)
                            surplus_funds = f"{surplus:.2f}"
                    except ValueError:
                        pass # Keep default "0.00" or handle error

                    data = {
                        'tax_deed_number': tax_deed,
                        'parcel_id': parcel_id,
                        'homestead': homestead,
                        'sale_date': sale_date,
                        'opening_bid': opening_bid,
                        'winning_bid': winning_bid,
                        'surplus_funds': surplus_funds,
                        'notes': notes
                    }
                    results.append(data)
                    
                except Exception as e:
                    logger.warning(f"Error parsing row: {e}")
                    continue
                    
        return results
