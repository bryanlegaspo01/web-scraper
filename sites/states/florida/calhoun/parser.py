from bs4 import BeautifulSoup


class CalhounParser:
    @staticmethod
    def parse_clerk_card(card_html):
        soup = BeautifulSoup(card_html, "lxml")
        data = {}
        # Find all label/strong pairs
        items = soup.find_all("div", tabindex="0")
        for item in items:
            label = item.find("label")
            value = item.find("strong")
            if label and value:
                key = (
                    label.get_text(strip=True)
                    .replace("#", "No")
                    .replace(" ", "_")
                    .lower()
                )
                data[key] = value.get_text(strip=True)
        return data

    @staticmethod
    def parse_beacon_summary(html):
        soup = BeautifulSoup(html, "lxml")
        info = {}
        # Schneider Corp / Beacon usually uses this table class for summaries
        rows = soup.select("table.tabular-data-two-column tr")
        for row in rows:
            th = row.find("th")
            td = row.find("td")
            if th and td:
                key = "appraiser_" + th.get_text(strip=True).replace(" ", "_").lower()
                info[key] = td.get_text(strip=True)
        return info
