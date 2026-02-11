class Selectors:
    # --- Navigation ---
    # Look for the 'Property Tax' or 'Search' links
    PROPERTY_TAX_LINK = "a#LNK_PROPERTY_SEARCH"
    COUNTY_DROPDOWN = "select#ST_COUNTY"
    SEARCH_INPUT = "input#SEARCH_TEXT"
    
    # --- Extraction ---
    RESULT_TABLE = "table.DataTable"
    PARCEL_ROWS = "tr.DataRow"
    
    # Column Indexes
    COL_PARCEL_ID = 0
    COL_OWNER_NAME = 1
    COL_STATUS = 4