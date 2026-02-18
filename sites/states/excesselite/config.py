# config.py

import os
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "https://excesselite.com"

LOGIN_URL = f"{BASE_URL}/login"
NATION_REPORTS_URL = f"{BASE_URL}/nation-listing"

EMAIL = os.getenv("SCRAPER_EMAIL")
PASSWORD = os.getenv("SCRAPER_PASSWORD")

OUTPUT_DIR = "output"
OUTPUT_FILE = "nation_reports.csv"

# Longer timeout for heavy pages (60 seconds)
DEFAULT_TIMEOUT = 60000

# Slow down actions slightly for stability (milliseconds)
SLOW_MO = 300
