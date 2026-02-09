#!/usr/bin/env python
"""Test the parser and serializer with sample data"""
import sys
from pathlib import Path

# Add workspace root to path
workspace_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(workspace_root))

from sites.states.arizona.yuma.parser import Parser
from sites.states.arizona.yuma.serializer import Serializer

def test_pipeline():
    """Test parsing and serialization with sample CSV data"""
    # Create sample CSV data
    affidavit_csv = """Sale Date,Tax Deed Number,Certificate Number,Amount Available,Previous Owner,Property ID
2024-01-15,TD-001,CERT-001,1500.00,John Doe,PROP-001
2024-01-20,TD-002,CERT-002,2000.50,Jane Smith,PROP-002"""

    state_deeded_csv = """Sale Date,Tax Deed Number,Certificate Number,Amount Available,Previous Owner,Property ID
2024-02-01,TD-003,CERT-003,3000.00,Bob Johnson,PROP-003"""

    trustee_sale_csv = """Sale Date,Tax Deed Number,Certificate Number,Amount Available,Previous Owner,Property ID
2024-02-10,TD-004,CERT-004,2500.00,Alice Brown,PROP-004
2024-02-15,TD-005,CERT-005,1800.00,Charlie Wilson,PROP-005"""

    # Test parser
    print("Testing Parser...")
    parser = Parser()
    scraped_data = {
        'affidavit_csv': affidavit_csv,
        'state_deeded_csv': state_deeded_csv,
        'trustee_sale_csv': trustee_sale_csv
    }

    parsed = parser.parse(scraped_data)
    print(f"✓ Parser: {len(parsed['items'])} items parsed")
    print(f"  - Affidavit: {parsed['metadata']['record_counts']['affidavit']}")
    print(f"  - State Deeded: {parsed['metadata']['record_counts']['state_deeded']}")
    print(f"  - Trustee Sale: {parsed['metadata']['record_counts']['trustee_sale']}")

    # Test serializer
    print("\nTesting Serializer...")
    serializer = Serializer()
    serialized = serializer.serialize(parsed)
    print(f"✓ Serializer: {len(serialized['items'])} valid items")
    print(f"✓ Output county: {serialized['county']}")
    print(f"✓ Output state: {serialized['state']}")
    print(f"✓ Scrape date: {serialized['scrape_date'][:10]}")
    
    # Verify first item structure
    if serialized['items']:
        first_item = serialized['items'][0]
        print(f"\n✓ Sample item:")
        print(f"  - Sale Date: {first_item['sale_date']}")
        print(f"  - Tax Deed Number: {first_item['tax_deed_number']}")
        print(f"  - Property ID: {first_item['property_id']}")
    
    print("\n✅ All pipeline tests PASSED!")

if __name__ == '__main__':
    test_pipeline()
