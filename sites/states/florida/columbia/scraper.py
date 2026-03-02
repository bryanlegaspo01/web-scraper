import requests
from bs4 import BeautifulSoup, FeatureNotFound
from .parser import ColumbiaParser
from requests.exceptions import RequestException, Timeout, HTTPError
from core.logger import get_logger
import json
from typing import Any

logger = get_logger("columbia_scraper")


def run_scraper(
    config: dict[str, Any],
    *,
    save_json: bool = False,
    json_file: str = "columbia_data.json",
) -> list[dict[str, Any]]:
    """
    Fetch webpage, parse table, return list of records.
    Optionally save results as JSON.
    """
    url = config["url"]
    headers = config.get("headers", {})

    try:
        response = requests.get(url, headers=headers, timeout=(5, 15))
        response.raise_for_status()
    except Timeout:
        logger.exception("Request timed out for %s", url)
        return []
    except HTTPError as e:
        logger.exception("HTTP error %s for %s", e.response.status_code, url)
        return []
    except RequestException:
        logger.exception("Request failed for %s", url)
        return []

    try:
        soup = BeautifulSoup(response.text, "lxml")
    except FeatureNotFound:
        logger.warning("lxml parser not available, falling back to html.parser")
        soup = BeautifulSoup(response.text, "html.parser")

    records = ColumbiaParser.parse_table(soup, source_url=url)

    if save_json:
        try:
            with open(json_file, "w", encoding="utf-8") as f:
                json.dump(records, f, indent=4)
            logger.info("Saved JSON data to %s", json_file)
        except OSError:
            logger.exception("Failed to save JSON file %s", json_file)
    return records
