import requests
import io
import pdfplumber


class MontgomeryScraper:
    def __init__(self, config):
        self.url = config['site']['url']

    def scrape(self):
        response = requests.get(self.url, timeout=30)
        response.raise_for_status()

        pdf_file = io.BytesIO(response.content)

        full_text = ""
        with pdfplumber.open(pdf_file) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    full_text += text + "\n"

        return full_text