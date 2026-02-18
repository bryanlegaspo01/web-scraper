"""Base scraper class"""
from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd


class BaseScraper(ABC):
    """Base class for all scrapers"""

    def __init__(self, config, driver):
        self.config = config
        self.driver = driver
        
    @abstractmethod
    def scrape(self):
        """Implement scraping logic"""
        pass

    def save_csv(self, records: list[dict], path: str | Path) -> None:
        path = Path(path) if not isinstance(path, Path) else path
        path.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(records).to_csv(path, index=False)
