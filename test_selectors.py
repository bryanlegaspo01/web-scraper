#!/usr/bin/env python
"""Simple test to check if selectors work"""
import sys
from pathlib import Path
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from core.browser import create_driver
from sites.states.arizona.yuma.css_selectors import Selectors

url = "https://www.yumacountyaz.gov/government/treasurer/excess-proceeds"

print(f"Testing selectors on {url}...")
print(f"AFFIDAVIT_LINK selector: {Selectors.AFFIDAVIT_LINK}")
print(f"STATE_DEEDED_LINK selector: {Selectors.STATE_DEEDED_LINK}")
print(f"TRUSTEE_SALE_LINK selector: {Selectors.TRUSTEE_SALE_LINK}")

config = {'headless': False}
driver = create_driver(config)

try:
    driver.get(url)
    time.sleep(3)
    
    print(f"\nPage title: {driver.title}")
    print(f"Page source length: {len(driver.page_source)}")
    
    # Try to find the affidavit link
    try:
        affidavit = driver.find_element(By.XPATH, Selectors.AFFIDAVIT_LINK)
        print(f"\n✓ Found Affidavit link!")
        print(f"  href: {affidavit.get_attribute('href')}")
        print(f"  text: {affidavit.text}")
    except Exception as e:
        print(f"\n✗ Could NOT find Affidavit link: {e}")
        
    # Try to find the state deeded link
    try:
        state_deeded = driver.find_element(By.XPATH, Selectors.STATE_DEEDED_LINK)
        print(f"\n✓ Found State Deeded link!")
        print(f"  href: {state_deeded.get_attribute('href')}")
        print(f"  text: {state_deeded.text}")
    except Exception as e:
        print(f"\n✗ Could NOT find State Deeded link: {e}")
        
    # Try to find the trustee sale link
    try:
        trustee_sale = driver.find_element(By.XPATH, Selectors.TRUSTEE_SALE_LINK)
        print(f"\n✓ Found Trustee Sale link!")
        print(f"  href: {trustee_sale.get_attribute('href')}")
        print(f"  text: {trustee_sale.text}")
    except Exception as e:
        print(f"\n✗ Could NOT find Trustee Sale link: {e}")
    
    # Show all links that contain "Excess" or "Deeded" or similar
    print(f"\n\nAll links on page containing 'Affidavit', 'Deeded', or 'Trustee':")
    all_links = driver.find_elements(By.TAG_NAME, 'a')
    for link in all_links:
        text = link.text.strip()
        if any(word in text for word in ['Affidavit', 'Deeded', 'Trustee', 'Excess', 'Proceed']):
            print(f"  - {text[:80]}")
            print(f"    href: {link.get_attribute('href')}")
    
finally:
    driver.quit()
    print("\n\nDone!")
