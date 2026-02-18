# run.py

import argparse
from taxdatascraper import ExcessEliteScraper  # fixed import to match file name


def main():
    parser = argparse.ArgumentParser(description="ExcessElite Tax Data Scraper")
    parser.add_argument(
        "--state",
        nargs="*",
        help="Specify state(s) to scrape (example: --state ohio georgia)"
    )
    args = parser.parse_args()

    selected_states = [s.lower() for s in args.state] if args.state else None
    scraper = ExcessEliteScraper(selected_states=selected_states)
    scraper.run()


if __name__ == "__main__":
    main()
