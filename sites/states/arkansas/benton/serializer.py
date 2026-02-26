import json
import csv
import os
from datetime import datetime

class BentonSerializer:
    def __init__(self, output_dir="data/processed/"):
        self.output_dir = output_dir
        # Ensure the directory exists
        os.makedirs(self.output_dir, exist_ok=True)

    def save_json(self, data, filename_prefix="benton_leads"):
        """Saves data to a JSON file with a timestamp"""
        if not data:
            return
            
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{filename_prefix}_{timestamp}.json"
        filepath = os.path.join(self.output_dir, filename)
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4, default=str)
            print(f"✅ JSON saved: {filepath}")
        except Exception as e:
            print(f"❌ Error saving JSON: {e}")

    def save_csv(self, data, filename_prefix="benton_leads"):
        """Saves data to a CSV file with a timestamp"""
        if not data:
            return

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{filename_prefix}_{timestamp}.csv"
        filepath = os.path.join(self.output_dir, filename)
        
        try:
            # Get headers from the first dictionary
            headers = data[0].keys()
            
            with open(filepath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=headers)
                writer.writeheader()
                writer.writerows(data)
            print(f"✅ CSV saved: {filepath}")
        except Exception as e:
            print(f"❌ Error saving CSV: {e}")