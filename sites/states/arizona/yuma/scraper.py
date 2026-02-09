from core.base.scraper import BaseScraper
from core.exceptions import ScraperException
from core.logger import get_logger
import time
import requests
import sys
from .css_selectors import Selectors
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
import io
import csv
from openpyxl import load_workbook
from PyPDF2 import PdfReader
import pandas as pd


logger = get_logger(__name__)


class Scraper(BaseScraper):
    def scrape(self):
        """
        Navigate to Yuma County excess proceeds page, extract 3 CSV download links,
        download them via HTTP, return dict with CSV strings.
        
        Returns:
            dict: {'affidavit_csv': '...', 'state_deeded_csv': '...', 'trustee_sale_csv': '...'}
        """
        try:
            # Navigate to the page
            url = self.config['site']['url']
            logger.info(f"Navigating to {url}")
            self.driver.get(url)
            
            # Wait for page to load
            wait_timeout = self.config['scraping'].get('wait_timeout', 20)
            waiter = WebDriverWait(self.driver, wait_timeout)
            
            logger.info(f"Page loaded. Title: {self.driver.title}")
            logger.info(f"Current URL: {self.driver.current_url}")
            logger.info(f"Page source length: {len(self.driver.page_source)}")
            
            # Wait for the page to have body content and JS to execute
            waiter.until(EC.presence_of_element_located((By.TAG_NAME, "body")))
            time.sleep(2)  # Extra wait for JavaScript rendering
            
            # Extract the 3 CSV download links from the selectors
            logger.info(f"Looking for affidavit link")
            try:
                affidavit_elem = waiter.until(
                    EC.presence_of_element_located((By.XPATH, Selectors.AFFIDAVIT_LINK))
                )
                logger.info(f"✓ Found affidavit link!")
            except Exception as e:
                logger.error(f"Failed to find affidavit element")
                logger.error(f"  Page title: {self.driver.title}")
                logger.error(f"  Current URL: {self.driver.current_url}")
                logger.error(f"  Page source length: {len(self.driver.page_source)}")
                
                # Save page source for inspection
                with open('page_source_debug.html', 'w', encoding='utf-8') as f:
                    f.write(self.driver.page_source)
                logger.error(f"  Page source saved to page_source_debug.html")
                logger.error(f"  First 1500 chars:\n{self.driver.page_source[:1500]}")
                
                # Search for all links on page
                logger.error(f"  Searching for any links...")
                all_links = self.driver.find_elements(By.TAG_NAME, "a")
                logger.error(f"  Found {len(all_links)} total links")
                for i, link in enumerate(all_links[:30]):
                    text = link.text.strip()
                    href = link.get_attribute('href')
                    logger.error(f"    Link {i}: '{text[:60]}' -> {href}")
                
                raise
            
            logger.info(f"Looking for state deeded link")
            try:
                state_deeded_elem = waiter.until(
                    EC.presence_of_element_located((By.XPATH, Selectors.STATE_DEEDED_LINK))
                )
                logger.info(f"✓ Found state deeded link!")
            except Exception as e:
                logger.error(f"Failed to find state deeded element: {e}")
                raise
            
            logger.info(f"Looking for trustee sale link")
            try:
                trustee_sale_elem = waiter.until(
                    EC.presence_of_element_located((By.XPATH, Selectors.TRUSTEE_SALE_LINK))
                )
                logger.info(f"✓ Found trustee sale link!")
            except Exception as e:
                logger.error(f"Failed to find trustee sale element: {e}")
                raise
            
            # Get download URLs from the elements
            affidavit_url = affidavit_elem.get_attribute('href')
            state_deeded_url = state_deeded_elem.get_attribute('href')
            trustee_sale_url = trustee_sale_elem.get_attribute('href')
            
            logger.info(f"✓ Extracted URLs:")
            logger.info(f"  Affidavit: {affidavit_url}")
            logger.info(f"  State Deeded: {state_deeded_url}")
            logger.info(f"  Trustee Sale: {trustee_sale_url}")
            
            # Build absolute URLs if needed (handle relative URLs)
            base_url = self.config['site']['url'].rsplit('/', 1)[0]
            affidavit_url = self._make_absolute_url(affidavit_url, base_url)
            state_deeded_url = self._make_absolute_url(state_deeded_url, base_url)
            trustee_sale_url = self._make_absolute_url(trustee_sale_url, base_url)
            
            logger.info(f"Absolute URLs:")
            logger.info(f"  Affidavit: {affidavit_url}")
            logger.info(f"  State Deeded: {state_deeded_url}")
            logger.info(f"  Trustee Sale: {trustee_sale_url}")
            
            # Download CSVs via HTTP requests with Selenium cookies
            logger.info(f"Downloading CSV files via HTTP...")
            cookies = {c['name']: c['value'] for c in self.driver.get_cookies()}
            
            logger.info(f"  Downloading affidavit CSV...")
            affidavit_csv = self._download_csv_http(affidavit_url, cookies)
            logger.info(f"  ✓ Affidavit CSV: {len(affidavit_csv)} chars")
            
            logger.info(f"  Downloading state deeded CSV...")
            state_deeded_csv = self._download_csv_http(state_deeded_url, cookies)
            logger.info(f"  ✓ State deeded CSV: {len(state_deeded_csv)} chars")
            
            logger.info(f"  Downloading trustee sale CSV...")
            trustee_sale_csv = self._download_csv_http(trustee_sale_url, cookies)
            logger.info(f"  ✓ Trustee sale CSV: {len(trustee_sale_csv)} chars")
            
            return {
                'affidavit_csv': affidavit_csv,
                'state_deeded_csv': state_deeded_csv,
                'trustee_sale_csv': trustee_sale_csv
            }
        
        except Exception as e:
            raise ScraperException(f"Failed to scrape Yuma County: {str(e)}")
    
    def _make_absolute_url(self, url, base):
        """Convert relative URL to absolute if needed"""
        if url.startswith('http'):
            return url
        return base + '/' + url.lstrip('/')
    
    def _download_csv_http(self, url, cookies):
        """
        Download file via HTTP GET request and convert to CSV if needed.
        Handles PDF, Excel (XLSX), and plain CSV formats.
        Includes retry logic with exponential backoff for transient server errors (5xx).
        
        Args:
            url: The download URL
            cookies: Cookies dict from Selenium
            
        Returns:
            CSV content as string
        """
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Referer': self.config['site']['url'],
            'Accept': 'text/csv, text/plain, */*',
            'Accept-Language': 'en-US,en;q=0.9',
            'Cache-Control': 'no-cache'
        }
        
        max_retries = self.config.get('scraping', {}).get('retry_attempts', 5)
        initial_retry_delay = self.config.get('scraping', {}).get('retry_delay', 2)
        
        last_exception = None
        
        for attempt in range(max_retries):
            try:
                logger.debug(f"Downloading from: {url} (attempt {attempt + 1}/{max_retries})")
                response = requests.get(url, cookies=cookies, headers=headers, timeout=30, allow_redirects=True)
                
                # Check for temporary/retryable errors before raising
                if response.status_code in [503, 502, 504, 429]:
                    # Service Unavailable, Bad Gateway, Gateway Timeout, Too Many Requests
                    if attempt < max_retries - 1:
                        retry_delay = initial_retry_delay * (2 ** attempt)
                        logger.warning(
                            f"Server returned {response.status_code}. "
                            f"Retrying in {retry_delay}s... (attempt {attempt + 1}/{max_retries})"
                        )
                        time.sleep(retry_delay)
                        continue
                    else:
                        # Last retry exhausted
                        raise requests.exceptions.HTTPError(
                            f"{response.status_code} Server Error: {response.reason} for url: {url}",
                            response=response
                        )
                
                response.raise_for_status()
                
                logger.debug(f"Response status: {response.status_code}")
                logger.debug(f"Content-Type: {response.headers.get('content-type', 'unknown')}")
                logger.debug(f"Response length: {len(response.content)} bytes")
                
                # Detect file type and convert to CSV if necessary
                content = self._detect_and_convert_to_csv(response.content, url)
                
                logger.debug(f"Converted content length: {len(content)} chars")
                logger.info(f"Successfully downloaded from {url}")
                return content
                
            except requests.exceptions.Timeout:
                last_exception = sys.exc_info()[1]
                if attempt < max_retries - 1:
                    retry_delay = initial_retry_delay * (2 ** attempt)
                    logger.warning(
                        f"Request timeout. Retrying in {retry_delay}s... "
                        f"(attempt {attempt + 1}/{max_retries})"
                    )
                    time.sleep(retry_delay)
                    continue
                    
            except requests.exceptions.ConnectionError:
                last_exception = sys.exc_info()[1]
                if attempt < max_retries - 1:
                    retry_delay = initial_retry_delay * (2 ** attempt)
                    logger.warning(
                        f"Connection error. Retrying in {retry_delay}s... "
                        f"(attempt {attempt + 1}/{max_retries})"
                    )
                    time.sleep(retry_delay)
                    continue
                    
            except requests.exceptions.HTTPError as e:
                last_exception = e
                # For 4xx errors, don't retry (client errors)
                if hasattr(e, 'response') and e.response is not None:
                    if 400 <= e.response.status_code < 500:
                        logger.error(f"Client error {e.response.status_code}: {e}")
                        raise ScraperException(f"Failed to download from {url}: {str(e)}")
                # For other HTTPErrors, we've already handled retryable 5xx above
                logger.error(f"Failed to download from {url}: {e}")
                if attempt >= max_retries - 1:
                    raise ScraperException(f"Failed to download from {url}: {str(e)}")
                    
            except Exception as e:
                last_exception = e
                logger.error(f"Unexpected error downloading from {url}: {e}")
                raise ScraperException(f"Failed to download from {url}: {str(e)}")
        
        # All retries exhausted
        logger.error(f"Failed to download after {max_retries} attempts")
        raise ScraperException(f"Failed to download from {url} after {max_retries} retries")
    
    def _detect_and_convert_to_csv(self, content, url):
        """
        Detect file type from content and convert to CSV if necessary.
        
        Args:
            content: Raw bytes from HTTP response
            url: Original URL (for context/logging)
            
        Returns:
            CSV content as string
        """
        # Check for PDF
        if content.startswith(b'%PDF'):
            logger.debug(f"Detected PDF file from {url}, converting to CSV...")
            return self._pdf_to_csv(content)
        
        # Check for Excel/XLSX (ZIP file signature)
        if content.startswith(b'PK\x03\x04'):
            logger.debug(f"Detected Excel file from {url}, converting to CSV...")
            return self._excel_to_csv(content)
        
        # Try to decode as text (assume CSV)
        try:
            text_content = content.decode('utf-8', errors='replace')
            logger.debug(f"Treating as text content (likely CSV)")
            return text_content
        except Exception as e:
            logger.error(f"Unable to decode as text: {e}")
            raise ScraperException(f"Unable to process downloaded file at {url}")
    
    def _pdf_to_csv(self, pdf_content):
        """
        Extract tables from PDF and convert to CSV format.
        
        Args:
            pdf_content: Raw PDF bytes
            
        Returns:
            CSV string
        """
        try:
            # Read PDF
            pdf_file = io.BytesIO(pdf_content)
            pdf_reader = PdfReader(pdf_file)
            
            logger.debug(f"PDF has {len(pdf_reader.pages)} pages")
            
            # Extract text from all pages
            all_text = []
            for page_num, page in enumerate(pdf_reader.pages):
                text = page.extract_text()
                if text:
                    all_text.append(text)
            
            # Join all text and try to parse as CSV
            full_text = '\n'.join(all_text)
            
            # If we can parse CSV-like data, return it; otherwise return as-is
            # Try to detect if it looks like CSV data by looking for commas or tabs
            lines = full_text.split('\n')
            if lines:
                # Check if first few lines look like CSV
                sample = lines[0] if lines else ''
                if ',' in sample or '\t' in sample:
                    logger.debug("PDF appears to contain tabular CSV-like data")
                    return full_text
                else:
                    # Try to convert tabular text to CSV
                    logger.debug("PDF contains text data, attempting to convert to CSV format")
                    return self._text_to_csv(full_text)
            
            return full_text
            
        except Exception as e:
            logger.error(f"Error extracting PDF: {e}")
            raise ScraperException(f"Failed to extract data from PDF: {str(e)}")
    
    def _excel_to_csv(self, excel_content):
        """
        Convert Excel spreadsheet to CSV format.
        
        Args:
            excel_content: Raw Excel file bytes
            
        Returns:
            CSV string
        """
        try:
            # Load Excel file from bytes
            excel_file = io.BytesIO(excel_content)
            workbook = load_workbook(excel_file)
            
            logger.debug(f"Excel has {len(workbook.sheetnames)} sheets: {workbook.sheetnames}")
            
            # Read first sheet
            sheet = workbook.active
            logger.debug(f"Reading sheet: {sheet.title}")
            
            # Convert sheet to CSV
            output = io.StringIO()
            writer = csv.writer(output)
            
            for row in sheet.iter_rows(values_only=True):
                writer.writerow(row)
            
            csv_content = output.getvalue()
            logger.debug(f"Converted Excel to CSV ({len(csv_content)} chars)")
            return csv_content
            
        except Exception as e:
            logger.error(f"Error converting Excel: {e}")
            raise ScraperException(f"Failed to convert Excel file: {str(e)}")
    
    def _text_to_csv(self, text):
        """
        Convert text data with whitespace-separated fields to CSV.
        
        Args:
            text: Text content with tabular data
            
        Returns:
            CSV string
        """
        try:
            # Try using pandas to parse and convert
            import pandas as pd
            
            # Try different separators
            for sep in ['\s+', '\t', ',,']:
                try:
                    df = pd.read_csv(io.StringIO(text), sep=sep, engine='python')
                    csv_output = df.to_csv(index=False)
                    logger.debug(f"Successfully converted text to CSV using separator: {repr(sep)}")
                    return csv_output
                except:
                    continue
            
            # If all else fails, return as-is
            logger.warning("Could not parse text as structured data, returning raw text")
            return text
            
        except Exception as e:
            logger.warning(f"Error converting text format: {e}, returning raw text")
            return text
