"""Base scraper class"""
from abc import ABC, abstractmethod
import pandas as pd

from pathlib import Path


class BaseScraper(ABC):
    """Base class for all scrapers"""

    def __init__(self, config: dict)-> None:
        self.config = config

    @abstractmethod
    def scrape(self):
        """Implement main scraping logic"""

    def save_csv(self, records: list[dict], path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(records).to_csv(path, index=False)
