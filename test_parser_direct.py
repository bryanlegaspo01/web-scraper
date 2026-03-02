"""Debug script to test parser directly"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))

from sites.states.arizona.yuma.parser import Parser

# Parse a sample trustee sale CSV
ts_csv = """TRUSTEE SALE PROCEEDS UPDATED 12/16/2025,,,,,,,,,

ATTORNEY,HOME OWNER & ADDRESS,CASE #,AMOUNT,TR #,DATE,AMOUNT PAID,CHECK#,BALANCE,DEP TO ST

"McCarthy, Holthus & Levine ","Wilbur/3599W 20th Ln, Yuma, AZ 85364",S1400CV201201103,32152.79,124138,2012-10-04 00:00:00,32152.79,44045,0,N/A
"""

parser = Parser()
result = parser._parse_csv(ts_csv, "test_trustee_sale")
print(f"\nParsed {len(result)} records")
if result:
    print("First record:")
    import json

    print(json.dumps(result[0], indent=2))
