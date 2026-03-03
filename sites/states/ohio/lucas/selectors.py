"""Selectors for HTML table-based scrapers.

This file is a legacy helper for sites that provide HTML tables. The
Lucas PDF-based scraper does not rely on these selectors, but they are
kept for reference and potential future HTML-based scrapers.
"""


class Selectors:
    # Table selectors
    TABLE = "table"
    TABLE_ROWS = "tr"
    TABLE_HEADERS = "th"
    TABLE_CELLS = "td"

    # Column positions (0-indexed) - example mapping
    COL_CASE_NUMBER = 0
    COL_PLAINTIFF = 1
    COL_DEFENDANT = 2
    COL_ADDRESS = 3
    COL_CITY_STATE_ZIP = 4
    COL_AMOUNT = 5

    # Minimum columns required for valid row
    MIN_COLUMNS = 6
