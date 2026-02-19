from core.base.scraper import BaseScraper
import logging

class MontgomeryALScraper(BaseScraper):
    def __init__(self, config, driver):
        """Initializes the scraper and passes config/driver to the base class."""
        super().__init__(config, driver)

    def scrape(self):
        """
        Returns the direct link to the Montgomery Tax Sale PDF.
        Matches the pdf_url variable expected by the run.py log.
        """
        pdf_url = "https://montgomery.capturecama.com/custom/PDF/TAX%20SALE%20LISTING%206-3-2025.PDF"
        
        # Fixed NameError: Variable name now matches the definition above
        self.logger.info(f"Directing parser to: {pdf_url}")
        
        return pdf_url