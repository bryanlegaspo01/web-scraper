"""CSS/XPath selectors for Citrus County Surplus Funds"""


class Selectors:
    """Selectors for Citrus County surplus funds site"""

    # ------------------------------------------------------------------ #
    # Navigation buttons (search page)
    # ------------------------------------------------------------------ #
    SURPLUS_FUNDS_BUTTON = (
        "//button[contains(text(), 'Surplus Funds')] | "
        "//a[contains(text(), 'Surplus Funds')] | "
        "//input[@value='Surplus Funds']"
    )
    SEARCH_BUTTON = (
        "//button[contains(text(), 'Search for Surplus Funds')] | "
        "//input[@value='Search for Surplus Funds']"
    )

    # ------------------------------------------------------------------ #
    # Results table
    # ------------------------------------------------------------------ #
    TABLE = "table"
    TABLE_ROWS = "tbody tr"
    TABLE_HEADERS = "thead th"
    TABLE_CELLS = "td"

    # Clickable link / element inside a result row that opens the detail page.
    # The first <td> in each row typically contains an anchor or is itself
    # clickable via an onclick handler.
    ROW_CLICKABLE = "td:first-child a, td:first-child"

    # ------------------------------------------------------------------ #
    # Pagination
    # ------------------------------------------------------------------ #
    NEXT_PAGE_BUTTON = "#next_pager"
    PREV_PAGE_BUTTON = "#prev_pager"
    FIRST_PAGE_BUTTON = "#first_pager"
    LAST_PAGE_BUTTON = "#last_pager"
    NEXT_PAGE_DISABLED = "#next_pager.ui-state-disabled"
    PAGE_INFO = "//*[contains(text(), 'Page ') and contains(text(), ' of ')]"

    # ------------------------------------------------------------------ #
    # Detail page – field labels and values
    # The TaxSmartWeb detail view renders a two-column <table> where the
    # left <td> holds a label and the right <td> holds the value, OR it
    # uses labelled <span> / <div> elements.  We target both patterns.
    # ------------------------------------------------------------------ #

    # Container that holds ALL detail content (adjust if needed)
    DETAIL_CONTAINER = "#taxdeedDetail, .detail-container, #detailPanel, div[id*='detail'], div[id*='Detail']"

    # Generic label→value row inside the detail table
    DETAIL_TABLE_ROWS = "table tr"

    # "Back to Search Results" button / link on the detail page
    BACK_BUTTON = (
        "//button[contains(., 'Back')] | "
        "//a[contains(., 'Back')] | "
        "//input[contains(@value, 'Back')] | "
        "//button[contains(., 'Search Results')] | "
        "//a[contains(., 'Search Results')]"
    )

    # ------------------------------------------------------------------ #
    # Detail field label text (used for label-based extraction)
    # These are the exact strings that appear in the left-hand label cell.
    # ------------------------------------------------------------------ #
    LABEL_CASE_NUMBER = "Case"
    LABEL_PARCEL_ID = "Parcel"
    LABEL_LEGAL_DESCRIPTION = "Legal"
    LABEL_APPLICANT = "Applicant"
    LABEL_PROPERTY_OWNERS = "Owner"
    LABEL_PROPERTY_ADDRESS = "Address"
    LABEL_SURPLUS = "Surplus"
