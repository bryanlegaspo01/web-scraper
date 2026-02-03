"""CSS Selectors for Okaloosa County property data"""

class Selectors:
    """
    Selectors for navigating the qpublic.schneidercorp.com interface
    Adjust these based on actual HTML structure you see in browser DevTools
    """
    
    # Main listing page selectors
    TABLE_CONTAINER = "table"  # Main data table
    TABLE_ROWS = "tr"  # Table rows
    TABLE_HEADERS = "th"  # Header cells
    TABLE_CELLS = "td"  # Data cells
    
    # Common qpublic structures
    DATA_TABLE = "table.DataTable"  # Often uses this class
    GRID_VIEW = "table[id*='GridView']"  # ASP.NET GridView
    
    # Parcel ID links (typically first column)
    PARCEL_LINK = "td:first-child a"  # Link in first column
    PARCEL_ID_CELL = "td:first-child"
    
    # Detail page selectors
    DETAIL_TABLE = "table"
    DETAIL_ROWS = "tr"
    LABEL_CELL = "td.label"  # Labels are often in td.label
    VALUE_CELL = "td.value"  # Values in td.value
    
    # Alternative structures
    INFO_ROWS = "tr"
    INFO_LABEL = "td:first-child"
    INFO_VALUE = "td:nth-child(2)"
    
    # Owner information
    OWNER_NAME = "td[id*='Owner']"
    OWNER_ADDRESS = "td[id*='Address']"
    
    # Property information
    PROPERTY_ADDRESS = "td[id*='Property']"
    ASSESSED_VALUE = "td[id*='Value']"
    SURPLUS_AMOUNT = "td[id*='Surplus']"
    
    # Date fields
    SALE_DATE = "td[id*='Date']"
    
    # Additional fields common in surplus funds
    CASE_NUMBER = "td[id*='Case']"
    STATUS = "td[id*='Status']"