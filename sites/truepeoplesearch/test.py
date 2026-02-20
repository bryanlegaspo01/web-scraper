import os
from dotenv import load_dotenv
from playwright.sync_api import sync_playwright

import playwright_stealth

print(dir(playwright_stealth))
# Load your .env variables
load_dotenv()

def test_run():
    with sync_playwright() as p:
        print("🔗 Connecting to Decodo Proxy...")
        
        # Pulling credentials from your .env
        proxy_settings = {
            "server": os.getenv("DECODO_PROXY_SERVER"),
            "username": os.getenv("DECODO_USERNAME"),
            "password": os.getenv("DECODO_PASSWORD")
        }

        # 1. Launch Browser with Proxy
        browser = p.chromium.launch(
            headless=False, 
            proxy=proxy_settings
        )
        
        # 2. Manual Stealth Settings
        # We set a realistic User-Agent and window size to look like a real person
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
            viewport={'width': 1280, 'height': 720}
        )
        
        page = context.new_page()

        # This small script hides the "webdriver" flag that websites use to detect bots
        page.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

        try:
            print("🌍 Navigating to TruePeopleSearch...")
            target = os.getenv("TARGET_URL") or "https://www.truepeoplesearch.com"
            
            # Navigate to the site
            page.goto(target, timeout=90000, wait_until="domcontentloaded")
            
            print(f"✅ Page Title: {page.title()}")
            print("🎉 Success! If you see the search bar on the screen, the proxy is working.")
            
            # Keep the browser open for 15 seconds so you can inspect it
            page.wait_for_timeout(15000) 
            
        except Exception as e:
            print(f"❌ Connection Error: {e}")
            print