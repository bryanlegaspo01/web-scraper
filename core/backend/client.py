"""Backend API client"""
import requests

class BackendClient:
    """Client for backend API"""

    def __init__(self, config):
        self.endpoint = config['endpoint']
        self.api_key = config['api_key']

    def send_data(self, data):
        """Send scraped data to backend"""
        pass
