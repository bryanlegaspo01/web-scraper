"""CSS/XPath selectors for Franklin County Unclaimed Sales Proceeds"""

class Selectors:
    """Selectors for Franklin County Unclaimed Sales Proceeds site"""

    # Table selectors
    TABLE = "table"
    TABLE_ROWS = "tr"
    TABLE_HEADERS = "th"
    TABLE_CELLS = "td"
    
    # Column positions (0-indexed)
    COL_CASE_NUMBER = 0
    COL_PLAINTIFF = 1
    COL_DEFENDANT = 2
    COL_ADDRESS = 3
    COL_CITY_STATE_ZIP = 4
    COL_AMOUNT = 5
    
    # Minimum columns required for valid row
    MIN_COLUMNS = 6