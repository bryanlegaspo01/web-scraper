import requests
from bs4 import BeautifulSoup, FeatureNotFound
from .parser import ColumbiaParser
from requests.exceptions import RequestException, Timeout, HTTPError
from core.logger import get_logger
import json, re, datetime
from typing import Any
import asyncio, logging
from playwright.async_api import async_playwright

logger = get_logger("columbia_scraper")
logging.basicConfig(level=logging.INFO)


def run_scraper(
    config: dict[str, Any],
    *,
    save_json: bool = False,
    json_file: str = "columbia_data.json"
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
        logger.warning(
            "lxml parser not available, falling back to html.parser"
        )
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


# ---------------- Playwright functions ----------------

PROPERTY_URL = "https://search.ccpafl.com"


async def scrape_property(
    page,
    parcel_id: str,
    owner_name: str,
    unclaimed_amount: float
):
    """
    Scrape Columbia County property details for a given parcel
    and owner (Grantor only).
    """

    try:
        await page.goto(
            PROPERTY_URL,
            wait_until="networkidle",
            timeout=45000
        )

        await page.wait_for_timeout(2000)

    except Exception as e:
        logging.warning(
            "Navigation failed for %s: %s",
            parcel_id,
            e
        )
        return None, None, "NAVIGATION FAILED"


    # Fill parcel ID and search
    try:

        await page.fill(
            "#tab-search-quick > div.unified-searches > div:nth-child(1) > form > input.dropdown",
            parcel_id
        )

        await page.wait_for_timeout(500)

        await page.click(
            "#tab-search-quick > div.unified-searches > div:nth-child(1) > form > button"
        )

        await page.wait_for_timeout(3000)

    except Exception as e:

        logging.warning(
            "Parcel input/click failed for %s: %s",
            parcel_id,
            e
        )

        return None, None, "INPUT/CLICK FAILED"



    # Click the first parcel link in search results
    try:

        await page.wait_for_selector(
            "#tab-search-quick > div.wide > table > tbody > tr > td:nth-child(1) > a",
            timeout=30000
        )

        await page.click(
            "#tab-search-quick > div.wide > table > tbody > tr > td:nth-child(1) > a"
        )

        await page.wait_for_load_state("networkidle")

        await page.wait_for_timeout(2000)

    except Exception as e:

        logging.warning(
            "Parcel click failed for %s: %s",
            parcel_id,
            e
        )

        return None, None, "PARCEL CLICK FAILED"



    # Wait for property table
    try:

        await page.wait_for_selector(
            "#content > main > section.sale > div > table.grid2",
            timeout=30000
        )

        rows = await page.query_selector_all(
            "#content > main > section.sale > div > table.grid2 tbody tr"
        )

    except Exception as e:

        logging.warning(
            "Table not found for %s: %s",
            parcel_id,
            e
        )

        return None, None, "TABLE NOT FOUND"



    # Clean owner name for matching
    match = re.match(
        r'^(.*?)(?:,\s*\d)',
        owner_name
    )

    owner_only = match.group(1) if match else owner_name.split(",")[0]

    owner_clean = re.sub(
        r'[^A-Z ]',
        '',
        owner_only.upper()
    ).strip()

    owner_parts = owner_clean.split()


    sales_price = None
    amount_owed = None

    status = "NO MATCH"

    best_match = None
    tax_deed_match = None
    name_match_only = None


    # Loop through rows
    for row in rows:

        type_text = (
            await (
                await row.query_selector("td:nth-child(5)")
            ).text_content()
        ).strip() if await row.query_selector("td:nth-child(5)") else ""

        date_text = (
            await (
                await row.query_selector("td:nth-child(2)")
            ).text_content()
        ).strip() if await row.query_selector("td:nth-child(2)") else ""

        ownership_text = (
            await (
                await row.query_selector("td:nth-child(8)")
            ).text_content()
        ).strip() if await row.query_selector("td:nth-child(8)") else ""


        if not ownership_text:
            continue


        # Only match Grantor
        grantor_match = re.search(
            r'Grantor:\s*(.*)',
            ownership_text,
            re.I
        )

        if not grantor_match:
            continue


        grantor = grantor_match.group(1).strip()

        grantor_clean = re.sub(
            r'[^A-Z ]',
            '',
            grantor.upper()
        ).strip()

        grantor_parts = grantor_clean.split()


        matched = any(
            part in grantor_parts
            for part in owner_parts
        )


        if not matched and "TAX DEED" not in type_text.upper():
            continue


        sales_text = (
            await (
                await row.query_selector("td:nth-child(7)")
            ).text_content()
        ).strip() if await row.query_selector("td:nth-child(7)") else ""


        try:

            price = float(
                sales_text.replace("$", "").replace(",", "")
            )

        except ValueError:
            continue


        year = date_text.split("-")[0] if date_text else ""


        if "TAX DEED" in type_text.upper() and year in ["2024", "2025", "2026"]:
            best_match = price
            break


        if "TAX DEED" in type_text.upper():
            tax_deed_match = price

        name_match_only = price


    if best_match:
        sales_price = best_match
        status = "MATCH YEAR"

    elif tax_deed_match:
        sales_price = tax_deed_match
        status = "MATCH TAX DEED"

    elif name_match_only:
        sales_price = name_match_only
        status = "MATCH NAME"


    if sales_price is not None:
        amount_owed = sales_price - unclaimed_amount


    logging.info(
        "Scrape result for Parcel %s: %s | Sales: %s | Amount Owed: %s",
        parcel_id,
        status,
        sales_price,
        amount_owed
    )

    return sales_price, amount_owed, status



async def get_browser():
    """
    Initialize Playwright browser and return page object.
    """

    playwright = await async_playwright().start()

    browser = await playwright.chromium.launch(
        headless=False
    )

    page = await browser.new_page()

    return playwright, browser, page