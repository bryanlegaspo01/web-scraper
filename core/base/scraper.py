"""Base scraper class"""
from abc import ABC, abstractmethod

class BaseScraper(ABC):
    """Base class for all county scrapers"""

    def __init__(self, config, driver):
        self.config = config
        self.driver = driver

    @abstractmethod
    def scrape(self):
        """Implement scraping logic"""
        pass
