class Selectors:
    # --- SITE A: TREASURER (EXCESS PROCEEDS) ---
    GRID = "#gridParcel"
    ROWS = "tr.k-master-row"
    NEXT_BTN = "#gridParcel a[title='Go to the next page']"

    # --- SITE B: ASSESSOR (PROPERTY ENRICHMENT) ---
    SEARCH_INPUT = "#tbParcel"
    SEARCH_SUBMIT = "#btnSubmit"
    
    # Detail Page - General Info
    LBL_OWNER = "#lblOwner1"
    LBL_ADDR1 = "#lblAddr1"
    LBL_ADDR2 = "#lblAddr2"
    LBL_ADDR3 = "#lblAddr3"
    LBL_LOCATION = "#lblLocation"
    LBL_SALE_PRICE = "#lblSalePrice"
    LBL_SALE_DATE = "#lblSaleDate"
    
    # Action Buttons
    BTN_OWNER_HISTORY = "#linkOwnerHistory"

    # --- OWNERSHIP HISTORY PAGE ---
    # Using the specific IDs found in the history table HTML
    HIST_CURRENT_OWNER = "#ContentPlaceHolder1_lblCurrentOwner"
    HIST_CURRENT_DATE = "#ContentPlaceHolder1_lblCurrentRecordedDate"
