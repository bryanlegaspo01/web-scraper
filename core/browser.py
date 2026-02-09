"""Selenium WebDriver factory"""
from selenium import webdriver
import time
import tempfile
import os

def create_driver(config):
    """Create configured WebDriver instance"""
    options = webdriver.ChromeOptions()
    
    # Add headers to avoid bot detection
    options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36')
    
    # Disable blink features that trigger anti-automation
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)
    options.add_argument("--disable-blink-features=AutomationControlled")
    
    # Additional options for better compatibility
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-web-resources')
    
    # Configure download directory for file downloads
    download_dir = tempfile.mkdtemp()
    prefs = {
        'download.default_directory': download_dir,
        'download.prompt_for_download': False,
        'safebrowsing.enabled': False
    }
    options.add_experimental_option('prefs', prefs)
    
    if config.get('headless'):
        options.add_argument('--headless=new')  # Use new headless mode
    
    driver = webdriver.Chrome(options=options)
    driver.download_dir = download_dir  # Store download dir on driver instance
    
    # Set timeouts
    driver.set_page_load_timeout(config.get('page_load_timeout', 30))
    driver.set_script_timeout(config.get('page_load_timeout', 30))
    
    return driver


