"""CSS selectors for Polk County surplus funds page"""


class Selectors:
    # Main data table - targets the main content table specifically
    # Using a more specific selector than just "table" to avoid header/nav tables
    # Try: 1) last large data table, 2) table with tbody, 3) table in main content area
    DATA_TABLE = "table[data-sortable], table.dataTable, .main-content table, [role='main'] table"
    # Fallback to a more general approach: get the largest table (not first one)
    TABLE_ROWS = "tr"
    TABLE_CELLS = "td"
    TABLE_HEADERS = "th"
