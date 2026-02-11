import os
import json

class BaxterSerializer:
    """Write each row to JSONL immediately"""

    def __init__(self, file_path):
        self.file_path = file_path
        os.makedirs(os.path.dirname(file_path), exist_ok=True)

    def write_row(self, row):
        with open(self.file_path, 'a', encoding='utf-8') as f:
            f.write(json.dumps(row) + "\n")
