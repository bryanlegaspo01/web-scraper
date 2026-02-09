class Selectors:
    # Main Grid Container
    GRID = "#gridParcel"
    
    # Rows inside the table body - using the specific Kendo class for stability
    ROWS = "tr.k-master-row"
    
    # Kendo Grid Columns (Mapped to the 4 primary data points)
    # Col 1: Parcel Number
    PARCEL_ID = "td:nth-child(1)"
    
    # Col 2: Owner (Extracts text even if hidden via CSS)
    OWNER = "td:nth-child(2)"
    
    # Col 3: Amount of Excess Proceeds
    AMOUNT = "td:nth-child(3)"
    
    # Col 4: Deed Recording Date
    DATE = "td:nth-child(4)"
    
    # Pagination Controls - Targeted specifically to avoid modal conflicts
    NEXT_BTN = "#gridParcel a[title='Go to the next page']"