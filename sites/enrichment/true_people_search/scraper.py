from core.browser import create_driver
from core.base.scraper import BaseScraper


class DecodoTestScraper(BaseScraper):
    def __init__(self, config):
        self.config = config
        # Ensure browser config has what it needs
        self.driver = create_driver(self.config["browser"])

    def scrape(self):
        try:
            url = self.config["site"]["url"]
            print(f"Navigating to {url}...")
            self.driver.get(url)

            # Wait for results to load
            print("Waiting for results...")
            import time

            time.sleep(5)  # simple wait for cloudflare/loading

            results = []

            # Find all result cards
            # TruePeopleSearch uses card-summary class for results
            try:
                cards = self.driver.find_elements("css selector", ".card-summary")
                print(f"Found {len(cards)} cards on the first page")

                for i, card in enumerate(cards):
                    try:
                        name_el = card.find_element("css selector", ".h4")
                        name = name_el.text.strip()
                    except Exception:
                        name = "Unknown"

                    try:
                        # Age is often in a span following the name or separate
                        age_text = card.text
                        import re

                        age_match = re.search(r"Age: (\d+)", age_text)
                        age = age_match.group(1) if age_match else "N/A"
                    except Exception:
                        age = "N/A"

                    results.append(
                        {
                            "name": name,
                            "age": age,
                            "raw_text": card.text[:100]
                            + "...",  # Snippet for verification
                        }
                    )

            except Exception as e:
                print(f"Error extracting cards: {e}")
                # Fallback: just return the page title to prove we got there
                results.append(
                    {"page_title": self.driver.find_element("tag name", "title").text}
                )

            return {"results": results, "count": len(results)}

        except Exception as e:
            print(f"Error during scraping: {e}")
            return {"error": str(e)}
        finally:
            self.driver.quit()
