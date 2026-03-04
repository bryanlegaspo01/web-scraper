import json
import os


class CalhounSerializer:
    @staticmethod
    def save_json(data, path):
        # Create directories if they don't exist
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)
