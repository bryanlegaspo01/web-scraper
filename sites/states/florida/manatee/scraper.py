import requests
from .selectors import Selectors


class ManateeScraper:
    """Scraper for Manatee County unclaimed funds"""
    
    def __init__(self, config):
        self.config = config
    
    def scrape(self):
        """Fetch the page HTML using requests"""
        url = self.config['site']['url']
        
        # Set a user agent to mimic a browser
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        # Make the request
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()  # Raise an error for bad status codes
        
        return response.text
