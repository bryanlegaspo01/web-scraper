

ExcessElite Scraper
A powerful, automated web scraper built with Python and Playwright to extract "Tax Sale Leads" from the ExcessElite platform. It features automated login, state-level filtering, and persistent storage to ensure no data is lost during long runs.

🚀 Features
Automated Authentication: Logs into the platform automatically using provided credentials.
Resume Capability: Automatically loads existing CSV data and skips previously processed records.
State Filtering: Optionally target specific states or scan the entire national database.
Robust Logging: Detailed logs stored in /logs to track progress and debug errors.
Safety Handling: Gracefully handles KeyboardInterrupt (Ctrl+C) by saving current progress before exiting.

🛠️ Installation
1. Clone the Repository
Bash
git clone <your-repo-url>
cd excess-elite-scraper
2. Install Dependencies
Ensure you have Python 3.8+ installed. Install the required packages:

Bash
pip install playwright
3. Install Browser Binaries
Playwright requires specific browser binaries to run:

Bash
playwright install chromium
⚙️ Configuration
Create a config.py file in the root directory with the following variables:

Python
# config.py

BASE_URL = "https://app.excesselite.com" # Replace with actual base URL if different
EMAIL = "your-email@example.com"
PASSWORD = "your-secure-password"

OUTPUT_DIR = "output"
OUTPUT_FILE = "leads_data.csv"

DEFAULT_TIMEOUT = 30000  # 30 seconds
SLOW_MO = 50             # Delay in ms to stay under the radar
📖 Usage
Basic Run
To scan all available states and counties for tax data:

Bash
python run.py
Filtering by State
To target specific states, modify the initialization in run.py:

Python
# run.py
from scraper import ExcessEliteScraper

How to run
 🔹 Run All States
python run.py

What happens:
Logs in
Scrapes every state
Saves progressively to CSV
Can be stopped anytime

Automatically resumes on next run

🔹 Run One Specific State
python run.py --state ohio

Other examples:

python run.py --state arkansas
python run.py --state georgia


This significantly reduces runtime.

🔹 Run Multiple States
python run.py --state ohio arkansas georgia



if __name__ == "__main__":
    # Scrape only Florida and Texas
    scraper = ExcessEliteScraper(selected_states=["Florida", "Texas"])
    scraper.run()
📁 Project Structure
File	Description
scraper.py	Contains the ExcessEliteScraper class logic.
run.py	The entry point for the application.
config.py	(User Created) Stores credentials and constants.
output/	Directory where CSV results are saved.
logs/	Directory for scraper.log files.
🛡️ How it Works
Init: Checks for an existing leads_data.csv to build a "processed" list.

Login: Navigates to the login page and enters credentials.

Discovery: Scans the national listing to find URLs for every state.

County Logic: For each state, it iterates through "County Cards."

Filtering: It only adds records where the lead type is explicitly identified as "Tax Sale Leads."

Auto-Save: Saves to the CSV every time a state is completed.

⚠️ Disclaimer
This tool is for educational purposes only. Ensure you comply with the website's Terms of Service and robots.txt before running automated scrapers.

