"""Okaloosa County scraper using BeautifulSoup"""

import requests
from bs4 import BeautifulSoup
from typing import List, Dict, Optional
import time
import logging
from pathlib import Path
import yaml

from .selectors import Selectors


class Scraper:
    """
    BeautifulSoup-based scraper for Okaloosa County surplus funds
    """
    
    def __init__(self, config_path: Optional[str] = None):
        """Initialize scraper with configuration"""
        if config_path is None:
            config_path = Path(__file__).parent / "config.yaml"
        
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        self.session = requests.Session()
        self.session.headers.update(self.config.get('headers', {}))
        self.logger = logging.getLogger(__name__)
        self.base_url = self.config['site']['url']
        
    def _make_request(self, url: str, retries: int = None) -> Optional[requests.Response]:
        """Make HTTP request with retry logic"""
        if retries is None:
            retries = self.config['scraping'].get('retry_attempts', 3)
        
        retry_delay = self.config['scraping'].get('retry_delay', 5)
        timeout = self.config['scraping'].get('timeout', 30)
        
        for attempt in range(retries):
            try:
                self.logger.info(f"Fetching {url} (attempt {attempt + 1}/{retries})")
                response = self.session.get(url, timeout=timeout)
                response.raise_for_status()
                return response
            except requests.exceptions.RequestException as e:
                self.logger.warning(f"Request failed (attempt {attempt + 1}/{retries}): {e}")
                if attempt < retries - 1:
                    time.sleep(retry_delay)
                else:
                    self.logger.error(f"All retry attempts failed for {url}")
                    return None
        
        return None
    
    def scrape_listing_page(self) -> List[Dict[str, str]]:
        """
        Scrape the main listing page to get all parcel IDs and basic info
        Returns list of dicts with parcel_id and detail_url
        """
        response = self._make_request(self.base_url)
        if not response:
            self.logger.error("Failed to fetch listing page")
            return []
        
        soup = BeautifulSoup(response.content, 'html.parser')
        parcels = []
        
        # Try to find the data table
        # Adjust selector based on what you see in browser DevTools
        table = soup.select_one(Selectors.DATA_TABLE) or soup.select_one(Selectors.GRID_VIEW) or soup.find('table')
        
        if not table:
            self.logger.error("Could not find data table on page")
            return []
        
        # Find all rows (skip header)
        rows = table.find_all('tr')[1:]  # Skip header row
        
        for row in rows:
            cells = row.find_all('td')
            if not cells:
                continue
            
            # Extract parcel ID and link
            # Typically first cell contains the parcel ID as a link
            first_cell = cells[0]
            link = first_cell.find('a')
            
            if link and link.get('href'):
                parcel_id = link.get_text(strip=True)
                href = link.get('href')
                
                # Construct full URL if relative
                if href.startswith('http'):
                    detail_url = href
                else:
                    # Handle relative URLs
                    base = self.base_url.split('?')[0]
                    base_domain = '/'.join(base.split('/')[:3])
                    if href.startswith('/'):
                        detail_url = base_domain + href
                    else:
                        detail_url = base_domain + '/' + href
                
                parcel_data = {
                    'parcel_id': parcel_id,
                    'detail_url': detail_url
                }
                
                # Try to extract additional info from table row
                if len(cells) > 1:
                    # Common columns: Parcel ID, Owner Name, Address, Value, etc.
                    # Adjust indices based on actual table structure
                    if len(cells) > 1:
                        parcel_data['owner_name'] = cells[1].get_text(strip=True) if len(cells) > 1 else ''
                    if len(cells) > 2:
                        parcel_data['property_address'] = cells[2].get_text(strip=True) if len(cells) > 2 else ''
                    if len(cells) > 3:
                        parcel_data['assessed_value'] = cells[3].get_text(strip=True) if len(cells) > 3 else ''
                
                parcels.append(parcel_data)
                self.logger.info(f"Found parcel: {parcel_id}")
        
        self.logger.info(f"Found {len(parcels)} parcels on listing page")
        return parcels
    
    def scrape_detail_page(self, detail_url: str) -> Dict[str, str]:
        """
        Scrape individual parcel detail page
        Returns dict with all available property information
        """
        response = self._make_request(detail_url)
        if not response:
            self.logger.error(f"Failed to fetch detail page: {detail_url}")
            return {}
        
        soup = BeautifulSoup(response.content, 'html.parser')
        details = {'source_url': detail_url}
        
        # Strategy 1: Look for label-value pairs in tables
        tables = soup.find_all('table')
        for table in tables:
            rows = table.find_all('tr')
            for row in rows:
                cells = row.find_all('td')
                if len(cells) >= 2:
                    # Assume first cell is label, second is value
                    label = cells[0].get_text(strip=True).lower().replace(':', '')
                    value = cells[1].get_text(strip=True)
                    
                    if label and value:
                        # Clean up label for use as dict key
                        key = label.replace(' ', '_').replace('-', '_')
                        details[key] = value
        
        # Strategy 2: Look for specific IDs or classes
        # (Add more specific selectors based on actual HTML structure)
        
        return details
    
    def scrape(self) -> List[Dict[str, str]]:
        """
        Main scraping method - scrapes listing page and all detail pages
        Returns list of complete parcel records
        """
        self.logger.info("Starting Okaloosa County scrape")
        
        # Step 1: Get all parcels from listing page
        parcels = self.scrape_listing_page()
        
        if not parcels:
            self.logger.warning("No parcels found on listing page")
            return []
        
        # Step 2: Scrape each detail page
        results = []
        for i, parcel in enumerate(parcels, 1):
            self.logger.info(f"Scraping parcel {i}/{len(parcels)}: {parcel['parcel_id']}")
            
            # Combine listing data with detail data
            detail_data = self.scrape_detail_page(parcel['detail_url'])
            full_record = {**parcel, **detail_data}
            results.append(full_record)
            
            # Be polite - add small delay between requests
            time.sleep(1)
        
        self.logger.info(f"Scraping complete. Collected {len(results)} records")
        return results
    
    def close(self):
        """Clean up resources"""
        self.session.close()