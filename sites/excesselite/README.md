🏠 Playwright Mortgage Scraper

Automated Mortgage Data scraper built with Python + Playwright that logs into ExcessElite, navigates to Mortgage Data, and exports counties with exactly 1 lead list into a CSV file.

📌 Features

🔐 Secure login using environment variables

🌐 Real Chrome browser (less bot detection)

🧠 Human-like delays

🎯 Scrape:

All states (--all)

Specific states (--states)

🔎 Filters counties with exactly 1 lead

📄 CSV export

🛠 Requirements

Python 3.9+

Google Chrome installed

Playwright

Pandas

📦 Installation
pip install playwright pandas
playwright install

🔐 Set Environment Variables
Windows (CMD)
set EMAIL=your_email
set PASSWORD=your_password

Windows (PowerShell)
$env:EMAIL="your_email"
$env:PASSWORD="your_password"

Mac/Linux
export EMAIL=your_email
export PASSWORD=your_password

▶️ Usage
Scrape All States
python scraper.py --all

Scrape Specific States
python scraper.py --states Arizona,Texas


✔️ State names are case-insensitive
✔️ Separate multiple states with commas

📊 Output

Creates:

mortgage_leads.csv

CSV Format
State	County	Lead Count	Lead Link
Nevada	Clark	1	https://excesselite.com/
...

Only counties with exactly 1 lead list are included.

🧠 How It Works

Launches Chrome via Playwright

Logs into ExcessElite

Collects available states

Navigates to Mortgage Data

Filters counties with 1 lead

Saves results to CSV