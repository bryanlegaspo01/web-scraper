import json
import csv
from pathlib import Path


class MarionSerializer:
    def save_json(self, data, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def save_csv(self, records, csv_path):
        if not records:
            print("No records to save in CSV.")
            return

        csv_path = Path(csv_path)
        csv_path.parent.mkdir(parents=True, exist_ok=True)

        # Collect all unique keys across records
        fieldnames = []
        for rec in records:
            for key in rec.keys():
                if key not in fieldnames:
                    fieldnames.append(key)

        with open(csv_path, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for rec in records:
                writer.writerow(rec)
