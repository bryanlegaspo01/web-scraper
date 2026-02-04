"""Selenium WebDriver factory"""
from selenium import webdriver

def create_driver(config):
    """Create configured WebDriver instance"""
    options = webdriver.ChromeOptions()
    if config.get('headless'):
        options.add_argument('--headless')
    return webdriver.Chrome(options=options)
