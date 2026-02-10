import pandas as pd
import json

from pathlib import Path
from core.logger import get_logger
from typing import Any

logger = get_logger("columbia_serializer")

class Serializer:
    @staticmethod
    def save_csv(records: list[dict[str, Any]], output_path: str | Path, filename: str) -> None:
        """
        Save a list of dictionaries to a CSV file.
        """
        if not records:
            logger.warning("No records to save to CSV.")
            return

        output_path = Path(output_path)
        output_path.mkdir(parents=True, exist_ok=True)
        output_file = output_path / filename

        if not records:
            logger.warning("No records to save to CSV.")
            return

        df = pd.DataFrame(records)
        df.to_csv(output_file, index=False)
        logger.info("Saved CSV with %d records to %s", len(df), output_file)
        logger.debug("Preview:\n%s", df.head())

    @staticmethod
    def save_json(records: list[dict[str, Any]], output_path: str | Path, filename: str) -> None:
        """
        Save a list of dictionaries to a JSON file.
        """
        output_path = Path(output_path)
        output_path.mkdir(parents=True, exist_ok=True)
        output_file = output_path / filename

        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(records, f, indent=4)
        logger.info("Saved JSON to %s", output_file)
