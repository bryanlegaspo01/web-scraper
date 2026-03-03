#!/usr/bin/env python
"""Quick test of the parser with sample data"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from sites.states.arizona.yuma.parser import Parser

# Sample state_deeded CSV content
state_deeded_csv = """STATE DEEDED PROPERTY EXCESS PROCEEDS 7/29/24,,,,,,,,,
PARCEL #,YEAR,EXCESS AMOUNT,LAST OWNER OF RECORD,TR #,LETTER DATE,AMOUNT PAID,CHECK #,AFFIDAVITDATE PD,DEP TO ST
165-31-011,2022,2622.2,"Lugo Antonio Cruz 1150 S 9TH AVE YUMA, AZ 85364",162157,2022-07-01 00:00:00,,,,
166-24-006,2022,1010.9,"Donald Stewart RT 2 BOX 292-H GLADSTONE, VA 24553",162157,2022-07-01 00:00:00,,,,
"""

# Sample trustee_sale CSV content
trustee_sale_csv = """TRUSTEE SALE PROCEEDS UPDATED 12/16/2025,,,,,,,,,
ATTORNEY,HOME OWNER & ADDRESS,CASE #,AMOUNT,TR #,DATE,AMOUNT PAID,CHECK#,BALANCE,DEP TO ST
"McCarthy, Holthus & Levine ","Wilbur/3599W 20th Ln, Yuma, AZ 85364",S1400CV201201103,32152.79,124138,2012-10-04 00:00:00,32152.79,44045,0,N/A
"McCarthy, Holthus & Levine ","Godoy/1107 S 9th Ave, Yuma, AZ 85364",S1400CV201201147,16446.15,124293,2012-10-17 00:00:00,16346.15,44304,0,N/A
"""

# Test parsing
parser = Parser()

print("\n=== Testing State Deeded CSV ===")
state_deeded_items = parser._parse_csv(state_deeded_csv, "state_deeded")
print(f"Parsed {len(state_deeded_items)} state deeded items")
for item in state_deeded_items[:2]:
    print(f"  {item}")

print("\n=== Testing Trustee Sale CSV ===")
trustee_sale_items = parser._parse_csv(trustee_sale_csv, "trustee_sale")
print(f"Parsed {len(trustee_sale_items)} trustee sale items")
for item in trustee_sale_items[:2]:
    print(f"  {item}")

print("\n=== Summary ===")
print(f"Total items: {len(state_deeded_items) + len(trustee_sale_items)}")
