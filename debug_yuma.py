#!/usr/bin/env python
"""Debug script to inspect the Yuma County page"""
import sys
from pathlib import Path
import time
from selenium import webdriver

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from core.browser import create_driver

url = "https://www.yumacountyaz.gov/government/treasurer/excess-proceeds"

print(f"Opening {url}...")

config = {'headless': False}
driver = create_driver(config)

try:
    driver.get(url)
    time.sleep(5)  # Wait a bit for content to load
    
    print(f"\nPage title: {driver.title}")
    print(f"Current URL: {driver.current_url}")
    print(f"Page source length: {len(driver.page_source)} bytes")
    print(f"\nFirst 2000 characters of page source:")
    print(driver.page_source[:2000])
    
    print(f"\n\nAll links on page:")
    all_links = driver.find_elements('css selector', 'a')
    print(f"Found {len(all_links)} total links")
    for i, link in enumerate(all_links):
        href = link.get_attribute('href')
        text = link.text
        title = link.get_attribute('title')
        print(f"  {i}: href={href}, title={title}, text={text[:50] if text else ''}")
    
    print(f"\n\nLooking for CSV/document download links...")
    csv_links = driver.find_elements('css selector', "a[href*='csv'], a[href*='CSV'], a[href*='download'], a[href*='document'], a[href*='show']")
    print(f"Found {len(csv_links)} document-related links")
    for i, link in enumerate(csv_links[:30]):  # Show first 30
        href = link.get_attribute('href')
        text = link.text
        title = link.get_attribute('title')
        print(f"  {i}: href={href}, title={title}, text={text}")
    
finally:
    driver.quit()
    print("\n\nDone!")

