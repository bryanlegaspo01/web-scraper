class Selectors:
    PDF_LINK = "a[href*='Tax-Deeds-Surplus']"

    # selectors.py
    MARION_URL = "https://nvweb.marioncountyclerk.org/browserviewtd/"
    SUNBIZ_URL = "https://search.sunbiz.org/Inquiry/CorporationSearch/ByName"

    SEARCH_BUTTON = "body > div:nth-child(1) > div.ng-isolate-scope > div > div.tab-pane.ng-scope.active > div > div.ng-isolate-scope > div > div.tab-pane.ng-scope.active > form > div > div > button:nth-child(2)"
    SEARCH_TAB = (
        "body > div:nth-child(1) > div.ng-isolate-scope > ul > li:nth-child(1) > a"
    )

    SUNBIZ_SELECTORS = {
        "principal": "#maincontent > div.searchResultDetail > div:nth-child(4)",
        "mailing": "#maincontent > div.searchResultDetail > div:nth-child(5)",
        "agent": "#maincontent > div.searchResultDetail > div:nth-child(6)",
        "first_result": "#search-results > table > tbody > tr:nth-child(1) > td.large-width > a",
    }
