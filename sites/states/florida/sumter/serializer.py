import csv
import json
from pathlib import Path
from core.logger import get_logger

logger = get_logger("sumter_serializer", log_file="logs/sumter_serializer.log")


def save_csv(data, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    if not data:
        logger.warning("No data to save in CSV")
        return

    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)
    logger.info(f"CSV saved at {path}")


def save_json(data, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    logger.info(f"JSON saved at {path}")
