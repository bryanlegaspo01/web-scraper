"""CSS/XPath selectors for Mohave County"""

class Selectors:
    """Selectors for Mohave County excess proceeds table"""

    # Table selectors
    TABLE = "table"  # Adjust this if the table has a specific class/id
    TABLE_ROWS = "table tbody tr"  # All data rows in the table
    
    # Column selectors (relative to each row)
    # Adjust the indices based on actual column positions (0-indexed)
    CASE_NUMBER = "td:nth-child(1)"
    TRUSTOR = "td:nth-child(2)"
    DEPOSIT_DATE = "td:nth-child(3)"
    DEPOSIT_AMOUNT = "td:nth-child(4)"
    CURRENT_BALANCE = "td:nth-child(5)"
