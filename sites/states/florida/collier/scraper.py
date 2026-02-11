import requests
import io
from PyPDF2 import PdfReader


class CollierScraper:
    """Scraper for Collier County excess proceeds PDF"""
    
    def __init__(self, config):
        self.config = config
    
    def scrape(self):
        """Download and extract text from PDF"""
        url = self.config['site']['url']
        
        # Set headers to mimic a browser
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        # Download the PDF
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        
        # Read PDF from bytes
        pdf_file = io.BytesIO(response.content)
        pdf_reader = PdfReader(pdf_file)
        
        # Extract text from all pages
        full_text = ""
        for page in pdf_reader.pages:
            full_text += page.extract_text() + "\n"
        
        return full_text