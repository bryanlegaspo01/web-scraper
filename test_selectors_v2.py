#!/usr/bin/env python
"""Simple test to verify the selectors and page access"""
import sys
from pathlib import Path
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

sys.path.insert(0, str(Path(__file__).parent))

from core.browser import create_driver
from sites.states.arizona.yuma.css_selectors import Selectors

url = "https://www.yumacountyaz.gov/government/treasurer/excess-proceeds"

print(f"Testing selectors on: {url}")
print(f"\nSelectors:")
print(f"  AFFIDAVIT: {Selectors.AFFIDAVIT_LINK}")
print(f"  STATE_DEEDED: {Selectors.STATE_DEEDED_LINK}")
print(f"  TRUSTEE_SALE: {Selectors.TRUSTEE_SALE_LINK}")

config = {'headless': False, 'wait_timeout': 20, 'page_load_timeout': 30}
driver = create_driver(config)

try:
    print(f"\nNavigating to URL...")
    driver.get(url)
    time.sleep(3)
    
    print(f"Page title: {driver.title}")
    print(f"Current URL: {driver.current_url}")
    print(f"Page source length: {len(driver.page_source)}")
    
    # Try to find links
    print(f"\nSearching for links with 'showpublisheddocument'...")
    all_doc_links = driver.find_elements(By.XPATH, "//a[contains(@href, 'showpublisheddocument')]")
    print(f"Found {len(all_doc_links)} document links total")
    for i, link in enumerate(all_doc_links):
        text = link.text.strip()
        href = link.get_attribute('href')[:80]  # Truncate for readability
        print(f"  {i}: {text}")
        print(f"     -> {href}...")
    
    # Test each selector
    print(f"\nTesting selectors:")
    
    try:
        elem = driver.find_element(By.XPATH, Selectors.AFFIDAVIT_LINK)
        print(f"✓ AFFIDAVIT found: {elem.text}")
        print(f"  href: {elem.get_attribute('href')[:80]}...")
    except Exception as e:
        print(f"✗ AFFIDAVIT not found: {e}")
    
    try:
        elem = driver.find_element(By.XPATH, Selectors.STATE_DEEDED_LINK)
        print(f"✓ STATE_DEEDED found: {elem.text}")
        print(f"  href: {elem.get_attribute('href')[:80]}...")
    except Exception as e:
        print(f"✗ STATE_DEEDED not found: {e}")
    
    try:
        elem = driver.find_element(By.XPATH, Selectors.TRUSTEE_SALE_LINK)
        print(f"✓ TRUSTEE_SALE found: {elem.text}")
        print(f"  href: {elem.get_attribute('href')[:80]}...")
    except Exception as e:
        print(f"✗ TRUSTEE_SALE not found: {e}")
    
finally:
    driver.quit()
    print("\nDone!")
