"""Base scraper class"""
from abc import ABC, abstractmethod

class BaseScraper(ABC):
    """Base class for all scrapers"""

    def __init__(self, config: dict):
        self.config = config

    @abstractmethod
    def scrape(self):
        """Implement main scraping logic"""
        pass

    def save_csv(self, records: list[dict], path):
        import pandas as pd
        from pathlib import Path

        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(records).to_csv(path, index=False)
