from core.base.parser import BaseParser
from bs4 import BeautifulSoup
import re

class HardeeParser(BaseParser):
    def clean_currency(self, value):
        """Standardize currency strings into floats"""
        if not value or not isinstance(value, str): 
            return 0.0
        # Remove $, commas, and whitespace
        return float(re.sub(r'[^\d.]', '', value))

    def parse(self, data_list):
        """Normalize data from both the Clerk and Appraiser sites"""
        final_leads = []
        
        for entry in data_list:
            # Create the base item using the 'Deep Data' extracted by the scraper
            item = {
                'mailing_address': entry.get('mailing_address'),
                'current_owner_name': entry.get('current_owner_name'),
                'prior_owner_human': entry.get('prior_owner_human'),
                'sale_amount_raw': entry.get('sale_amount'),
                'year': entry.get('year')
            }

            # 1. Parse Primary Clerk HTML for Bid and Status
            soup_p = BeautifulSoup(entry['primary_html'], 'html.parser')
            card_text = soup_p.get_text(separator=' ')
            
            # Extract Parcel Number from the card text
            parcel_match = re.search(r'Parcel Number\s+([\d-]+)', card_text)
            item['Parcel Number'] = parcel_match.group(1) if parcel_match else "Unknown"

            # 2. Surplus Calculation
            # Opening Bid
            bid_match = re.search(r'Opening Bid\s+\$([\d,.]+)', card_text)
            opening_bid = self.clean_currency(bid_match.group(1)) if bid_match else 0.0
            
            # Sold Price (Usually found in the 'Status' line: "Sold for $27,000.00")
            sold_match = re.search(r'Sold for\s+\$([\d,.]+)', card_text)
            if sold_match:
                sold_price = self.clean_currency(sold_match.group(1))
                # Surplus = Sold Price - Opening Bid
                item['surplus'] = max(0.0, sold_price - opening_bid)
            else:
                item['surplus'] = 0.0
            
            final_leads.append(item)

        return {'items': final_leads}