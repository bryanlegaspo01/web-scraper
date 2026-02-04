"""Microsoft Edge WebDriver factory - Manual Configuration"""
from selenium import webdriver
from selenium.webdriver.edge.service import Service
import os

def create_driver(config):
    options = webdriver.EdgeOptions()
    
    # --- Stealth Settings ---
    options.add_argument('--disable-blink-features=AutomationControlled')
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)

    if config.get('headless'):
        options.add_argument('--headless=new')
    
    # --- MANUAL PATH FIX ---
    # Point this to the exact place you saved msedgedriver.exe
    driver_path = r"C:\Users\James Wolfe\Documents\Metawatt\surplus-scraper\msedgedriver.exe"
    
    if not os.path.exists(driver_path):
        raise FileNotFoundError(f"Driver not found at {driver_path}. Please download it manually.")

    # We use the Service object to point to your local file
    service = Service(executable_path=driver_path)
    driver = webdriver.Edge(service=service, options=options)
    
    return driver