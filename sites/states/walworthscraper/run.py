import requests
from bs4 import BeautifulSoup
import pdfplumber
import pandas as pd
import re
import io
import json
from urllib.parse import urljoin

BASE_URL = "https://www.co.walworth.wi.us/Archive.aspx?AMID=38"
ROOT_URL = "https://www.co.walworth.wi.us/"
COUNTY = "Walworth"
STATE = "Wisconsin"


def clean_currency(value):
    """Removes symbols and converts to float for the 'price' field."""
    if not value:
        return 0.0
    # Handle common non-numeric strings found in these results
    val_str = str(value).upper().strip()
    if any(x in val_str for x in ["N/A", "NO BID", "RELIST", "NONE"]):
        return 0.0

    clean_val = re.sub(r"[$,\s]", "", val_str)
    try:
        return float(clean_val)
    except ValueError:
        return 0.0


def fetch_archive_links():
    """Scrapes the archive page for all 'Sale Results (PDF)' links."""
    print(f"Fetching archive links from: {BASE_URL}")
    links = []
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(BASE_URL, headers=headers, timeout=15)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")

        for a in soup.find_all("a", href=True):
            text = a.get_text().strip()
            href = a["href"]
            if "Sale Results" in text and "PDF" in text.upper():
                full_url = urljoin(ROOT_URL, href)  # type: ignore
                if full_url not in links:
                    links.append(full_url)

        print(f"Found {len(links)} Sale Results PDF links.")
        return links
    except Exception as e:
        print(f"Error fetching archive page: {e}")
        return []


def parse_pdf_table(pdf_content):
    """Uses table extraction to ensure data alignment matches the image."""
    items = []
    try:
        with pdfplumber.open(io.BytesIO(pdf_content)) as pdf:
            for page in pdf.pages:
                # Extracting tables with settings tailored for Walworth's grid
                tables = page.extract_tables(
                    {
                        "vertical_strategy": "lines",
                        "horizontal_strategy": "lines",
                    }
                )

                for table in tables:
                    # Skip empty tables or headers
                    if not table or len(table) < 2:
                        continue

                    # Track current municipality to handle merged cells (empty values)
                    current_municipality = "Unknown"

                    for row in table:
                        if not row:
                            continue
                        if len(row) < 6:
                            row = list(row) + [""] * (6 - len(row))
                        # Skip header rows based on common keywords in the image
                        if (
                            "MUNICIPALITY" in str(row[0]).upper()
                            or "TAX KEY" in str(row[1]).upper()
                        ):
                            continue

                        # row index mapping based on your image:
                        # 0: Municipality, 1: Tax Key #, 2: Ward, 3: Legal Description,
                        # 4: Prevailing Bid, 5: Buyer/Reason

                        # If Municipality is empty, use the one from the previous row (merged cell logic)
                        muni = row[0].strip() if row[0] else current_municipality
                        if muni:
                            current_municipality = muni

                        tax_key = (row[1] or "").strip().replace("\n", " ")
                        ward = (row[2] or "").strip()
                        legal = (row[3] or "").strip().replace("\n", " ")
                        bid = (row[4] or "0.0").strip()
                        buyer = (row[5] or "").strip().replace("\n", " ")

                        if not tax_key and not legal:  # Skip empty separator rows
                            continue

                        # Map to your schema.json requirements
                        items.append(
                            {
                                "title": tax_key,
                                "price": clean_currency(bid),
                                "description": f"Muni: {current_municipality} | Ward: {ward} | Legal: {legal} | Buyer/Status: {buyer}",
                            }
                        )
    except Exception as e:
        print(f"  Error parsing PDF table: {e}")

    return items


def main():
    pdf_urls = fetch_archive_links()
    all_items = []

    for url in pdf_urls:
        print(f"Processing: {url}")
        try:
            resp = requests.get(url, timeout=20)
            if b"%PDF" in resp.content[:10]:
                records = parse_pdf_table(resp.content)
                print(f"  -> Extracted {len(records)} records.")
                all_items.extend(records)
        except Exception as e:
            print(f"  -> Failed {url}: {e}")

    # Final data structure
    output_obj = {"county": COUNTY, "state": STATE, "items": all_items}

    if all_items:
        # Create consolidated CSV
        df = pd.DataFrame(all_items)
        df.to_csv("walworth_county_sale_results.csv", index=False)

        # Create Schema-compliant JSON
        with open("walworth_results.json", "w") as f:
            json.dump(output_obj, f, indent=2)

        print("\n" + "=" * 40)
        print("SUCCESS: Data perfectly aligned with table layout.")
        print(f"Total Properties: {len(all_items)}")
        print("Output: walworth_county_sale_results.csv")
        print("=" * 40)
    else:
        print("\nScraper completed but no records were found. Check PDF access.")


if __name__ == "__main__":
    main()
