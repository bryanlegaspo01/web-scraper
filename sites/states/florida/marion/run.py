from sites.states.florida.marion.scraper import Scraper

CONFIG = {
    "data_dir": "data/raw",
    "pdf_url": "https://www.marioncountyclerk.org/uploads/2026/01/Copy-of-Tax-Deeds-Surplus-Funds-2026-01-23.pdf",
    "headless": True,
}

def main():
    scraper = Scraper(CONFIG)
    scraper.scrape()

if __name__ == "__main__":
    main()
