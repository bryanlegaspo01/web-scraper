class Selectors:
    # --- Primary Site: Hardee Clerk ---
    YEAR_DROPDOWN_BTN = "button.border-primary.bg-primary"
    PROPERTY_CARD = "div.grid.border"
    APPRAISER_LINK = "a.bg-primary"

    # --- Secondary Site: qPublic (STABLE VERSION) ---
    # Targets the exact 'Agree' button using text and class
    AGREE_BUTTON = "a:has-text('Agree'), .btn-primary.button-1" 
    
    # Using text-anchors instead of unstable numeric IDs
    LOCATION_ROW = "tr:has-text('Location Address')"
    OWNER_ROW = "tr:has-text('Owner Name')"
    
    # Sales Table
    SALES_TABLE_ROWS = "table[id*='grdSales'] tbody tr"
    COL_SALE_PRICE = 2
    COL_INSTRUMENT = 3
    COL_GRANTOR = 9
    COL_GRANTEE = 10