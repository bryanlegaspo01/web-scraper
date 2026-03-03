class Selectors:

    # =========================================================================
    # Phase 1 — Manatee County static site (requests + BeautifulSoup)
    # =========================================================================

    TABLE              = "table"
    ROWS               = "table tbody tr"
    CASE_NUMBER        = "td:nth-child(1)"
    SALE_DATE          = "td:nth-child(2)"
    PROPERTY_OWNER     = "td:nth-child(3)"
    SURPLUS_FUNDS      = "td:nth-child(5)"
    ONE_YEAR_FROM_SALE = "td:nth-child(7)"

    # =========================================================================
    # Phase 2 — RealTDM search page
    # URL: https://manatee.realtdm.com/public/cases/list
    # =========================================================================

    REALTDM_CASE_NUMBER_INPUT = "input#filterCaseNumber"

    REALTDM_SEARCH_BUTTON = "button.filters-submit"

    REALTDM_RESULTS_TABLE = "table#county-setup"

    REALTDM_RESULT_ROWS = "table#county-setup tbody tr.load-case"

    REALTDM_RESULT_CASE_NUMBER_CELL = "td:nth-child(3)"

    REALTDM_RESULT_PARCEL_NUMBER_CELL = "td:nth-child(6)"

    REALTDM_FILTER_TOGGLE_BTN = (
        "button.btn-toggle-box[data-container='publicCaseFilters']"
    )

    REALTDM_FILTER_PANEL = "div#publicCaseFilters"

    # =========================================================================
    # Phase 3 — Manatee PAO parcel page (direct HTML scrape)
    # =========================================================================
   
    PAO_SITUS_ADDRESS_LABEL = "div.col-sm-2"

    PAO_SALES_TABLE   = "table#tableSales"

    PAO_SALES_TABLE_BODY = "table#tableSales"
