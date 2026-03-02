class COSLSelectors:
    """Selectors for the Commissioner of State Lands (Excess Proceeds)"""

    # The search form elements
    COUNTY_DROPDOWN = (
        "select#ContentPlaceHolder1_ddlCounty"  # Common ID pattern for .NET
    )
    SEARCH_BUTTON = (
        "input[type='submit'][value='Search']"  # Or just "input[type='submit']"
    )

    # The results table
    # We use a more general selector to catch the table once it loads
    RESULTS_TABLE = "table.table"
    TABLE_ROWS = "table.table tbody tr"

    # Pagination
    NEXT_PAGE_BTN = "ul.pagination li a[rel='next']"

    # Column Indices (These might need adjustment after the first successful run)
    COL_PARCEL = 0
    COL_OWNER = 1
    COL_AMOUNT = 3  # Check if this column is actually Amount or Date
    COL_DATE = 4
