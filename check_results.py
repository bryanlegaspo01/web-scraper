import json
from pathlib import Path

output_file = Path("sites/states/arizona/yuma/data/arizona/yuma/2026-02-09.json")

with open(output_file, "r") as f:
    data = json.load(f)

print(f"Total items: {len(data['items'])}")

# Check property_ids to see which came from which source
items = data["items"]
cases = [item for item in items if "S1400CV" in item.get("property_id", "")]
parcels = [
    item
    for item in items
    if "-" in item.get("property_id", "")
    and "S1400CV" not in item.get("property_id", "")
]

print(f"Parcel records (state deeded): {len(parcels)}")
print(f"Case records (trustee sale): {len(cases)}")

if cases:
    print("\nFirst trustee sale record:")
    print(json.dumps(cases[0], indent=2))
