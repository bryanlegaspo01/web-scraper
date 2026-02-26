# Search form (Home tab)
CASE_NUMBER_INPUT = "#gen_case_number"
SEARCH_BUTTON = "#btn btn-success"          

# Results table 
RESULTS_TBODY = "#tblSearchResults"
RESULTS_ROWS = "#tblSearchResults tr"         

# Cookie/Disclaimer consent buttons (tried in order)
AGREE_BUTTON_SELECTORS = [
    "button:has-text('I Agree')",
    "button:has-text('I Accept')",
    "button:has-text('Agree')",
    "button:has-text('Accept')",
    "#agreeButton",
    "#acceptButton",
    ".btn-agree",
    ".btn-accept",
    ".cookie-accept",
    "a:has-text('I Agree')",
    "a:has-text('I Accept')",
    "a:has-text('Agree')",
]

# Results row columns (0-indexed)
COL_CASE_NUMBER = 0
COL_CASE_TYPE   = 1
COL_PLAINTIFF   = 2
COL_DEFENDANT   = 3
COL_STATUS      = 4
COL_PARTY_ROLE  = 5
