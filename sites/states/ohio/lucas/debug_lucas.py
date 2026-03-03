"""Simple PDF debug runner for Lucas County scraping"""

import yaml
from pathlib import Path
import requests
from PyPDF2 import PdfReader

from .parser import LucasParser


def debug_pdf():
    print("=" * 60)
    print("LUCAS COUNTY (OH) PDF SCRAPER - DEBUG MODE")
    print("=" * 60)

    base_path = Path(__file__).parent
    with open(base_path / "config.yaml") as f:
        config = yaml.safe_load(f)

    url = config["site"]["base_url"]
    print(f"URL: {url}")

    try:
        resp = requests.get(url, timeout=30)
        resp.raise_for_status()

        # Try to find PDF link if page provided
        pdf_url = url
        if not url.lower().endswith(
            ".pdf"
        ) and "application/pdf" not in resp.headers.get("content-type", ""):
            from bs4 import BeautifulSoup

            soup = BeautifulSoup(resp.text, "lxml")
            for a in soup.find_all("a", href=True):
                if a["href"].lower().endswith(".pdf"):
                    pdf_url = requests.compat.urljoin(url, a["href"])
                    break

        print(f"Downloading PDF: {pdf_url}")
        r2 = requests.get(pdf_url, stream=True, timeout=60)
        r2.raise_for_status()
        tmp = Path("debug_tmp.pdf")
        with open(tmp, "wb") as fh:
            for chunk in r2.iter_content(8192):
                fh.write(chunk)

        print("Extracting text from PDF")
        reader = PdfReader(str(tmp))
        txt_parts = []
        for p in reader.pages:
            txt_parts.append(p.extract_text() or "")
        text = "\n\n".join(txt_parts)

        with open("debug_pdf_text.txt", "w", encoding="utf-8") as f:
            f.write(text)

        print("Saved extracted text to debug_pdf_text.txt")

        parser = LucasParser()
        parsed = parser.parse(text)
        print(f"Parsed {len(parsed.get('items', []))} blocks")
        if parsed.get("items"):
            import json

            print(json.dumps(parsed["items"][0], indent=2))

    except Exception as e:
        print("ERROR:", str(e))


if __name__ == "__main__":
    debug_pdf()
