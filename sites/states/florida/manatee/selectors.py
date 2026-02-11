class Selectors:
    """CSS selectors for Manatee County unclaimed funds table"""
    
    # Main table - the table contains the unclaimed funds data
    TABLE = "table"
    
    # All data rows 
    ROWS = "table tbody tr"
    
    # Column positions based on the table structure
    CASE_NUMBER = "td:nth-child(1)"
    SALE_DATE = "td:nth-child(2)"
    PROPERTY_OWNER = "td:nth-child(3)"
    SURPLUS_FUNDS = "td:nth-child(5)"  # Column 5
    ONE_YEAR_FROM_SALE = "td:nth-child(7)"  # Column 7 
