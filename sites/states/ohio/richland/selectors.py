"""CSS selectors for Richland County qPublic surplus funds table"""


class Selectors:
    SALES_LIST_BUTTON = "a:has-text('Sales List')"

    TABLE = "table.table"
    ROWS = "table.table tbody tr"

    PARCEL_ID = "td:nth-child(2)"
    ADDRESS = "td:nth-child(3)"
    SALE_DATE = "td:nth-child(6)"
    SALE_PRICE = "td:nth-child(7)"
    REASON = "td:nth-child(6)"
    ACRES = "td:nth-child(9)"
    PARCEL_CLASS = "td:nth-child(13)"
    TAX_DISTRICT = "td:nth-child(11)"
    YEAR_BUILT = "td:nth-child(12)"
    SQUARE_FT = "td:nth-child(13)"
    PRICE_PER_SQFT = "td:nth-child(14)"
    NEIGHBORHOOD = "td:nth-child(15)"
    SEC_TWP_RNG = "td:nth-child(16)"

    NEXT_PAGE = "a.next"
    PAGINATION = "ul.pagination"
