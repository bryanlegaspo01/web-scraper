"""Private Playwright Factory for Clark County"""
from playwright.sync_api import sync_playwright
from playwright_stealth import Stealth
import random

def create_playwright_session():
    """Starts a Playwright session just for this module to avoid core conflicts."""
    p = sync_playwright().start()
    
    user_agents = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ]
    
    browser = p.chromium.launch(
        headless=False, 
        args=["--disable-blink-features=AutomationControlled"]
    )
    
    context = browser.new_context(
        user_agent=random.choice(user_agents),
        viewport={'width': 1920, 'height': 1080}
    )
    
    page = context.new_page()
    Stealth().apply_stealth_sync(page)
    
    return p, browser, context, page