"""Base scraper class"""
from core.logger import get_logger

class BaseScraper:
    def __init__(self, config, driver):
        self.config = config
        self.driver = driver
        # Dynamically set logger based on the county/state in config
        name = f"{config['site']['state']}.{config['site']['county']}"
        self.logger = get_logger(name)

    def scrape(self):
        """Must be implemented by the county scraper"""
        raise NotImplementedError("Each scraper must implement the scrape() method")