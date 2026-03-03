from core.base.parser import BaseParser
from .selectors import Selectors
from bs4 import BeautifulSoup
import re

class ClarkParser(BaseParser):
    def clean_money(self, val):
        """Standardizes currency strings into floats for filtering"""
        if not val: return 0.0
        # Removes symbols like $, commas, and non-numeric characters
        clean_val = re.sub(r'[^\d.]', '', val)
        try:
            return float(clean_val)
        except ValueError:
            return 0.0

    def parse(self, html_list):
        leads = []
        
        for i, html in enumerate(html_list):
            soup = BeautifulSoup(html, 'html.parser')
            # Finding rows based on the stable Kendo 'master-row' class
            rows = soup.find_all("tr", class_="k-master-row")
            
            print(f"Processing Page {i+1}: Found {len(rows)} raw rows.")
            
            for row in rows:
                cells = row.find_all("td")
                
                # Verify row contains full data: Parcel, Owner, Amount, and Date
                if len(cells) >= 4:
                    raw_amount = cells[2].get_text(strip=True)
                    surplus_amount = self.clean_money(raw_amount)
                    
                    # TEAM LEAD FILTER: Only extract properties with a positive surplus
                    if surplus_amount > 0:
                        item = {
                            "parcel_id": cells[0].get_text(strip=True),
                            "owner_name": cells[1].get_text(strip=True) or "Unknown",
                            "surplus_amount": surplus_amount,
                            "raw_amount": raw_amount,
                            "deed_date": cells[3].get_text(strip=True)
                        }
                        leads.append(item)
                    else:
                        # Skip entries where no extra money was generated
                        continue
        
        return {"items": leads}
