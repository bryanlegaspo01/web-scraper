"""Playwright Browser Factory - Production Stealth Version"""
from playwright.sync_api import sync_playwright
from playwright_stealth import Stealth
import random

def create_browser_session():
    """Starts a Playwright session with fingerprints masked to bypass bot detection."""
    p = sync_playwright().start()
    
    user_agents = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ]
    
    # Launch with headless=False so you can see the scraper working in real-time
    browser = p.chromium.launch(
        headless=False, 
        args=["--disable-blink-features=AutomationControlled"]
    )
    
    context = browser.new_context(
        user_agent=random.choice(user_agents),
        viewport={'width': 1920, 'height': 1080}
    )
    
    page = context.new_page()
    
    # Apply stealth fingerprints to hide the fact that this is an automated script
    stealth_obj = Stealth()
    stealth_obj.apply_stealth_sync(page)
    
    return p, browser, context, page