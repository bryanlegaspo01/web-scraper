class Selectors:
    """XPath selectors for Yuma County excess proceeds CSV links"""

    # Three CSV document links on the treasurer's page
    # Link 1: "Affidavit of State Deeded Property Ownership ( Excess Proceeds)"
    # Link 2: "State Deeded Sale Excess Proceeds"
    # Link 3: "Trustee Sale Excess Proceeds"
    AFFIDAVIT_LINK = "//a[contains(text(), 'Affidavit') and contains(@href, 'showpublisheddocument')]"
    STATE_DEEDED_LINK = "//a[contains(text(), 'State Deeded Sale') and contains(@href, 'showpublisheddocument')]"
    TRUSTEE_SALE_LINK = "//a[contains(text(), 'Trustee Sale') and contains(@href, 'showpublisheddocument')]"
