import re
from selenium.webdriver.common.by import By


class Selectors:
    """Centralized patterns/selectors for Collier County (PDF + Appraiser)"""

    # ----------------------------- #
    # PDF patterns                  #
    # ----------------------------- #

    DATE_PATTERN = r"\d{2}/\d{2}/\d{4}"
    TDA_PATTERN = r"\d{5}"
    CURRENCY_PATTERN = r"\$\s*[\d,]+\.\d{2}"

    @staticmethod
    def parse_currency(text: str) -> str:
        match = re.search(r"\$\s*([\d,]+\.\d{2})", text or "")
        return match.group(0).strip() if match else ""

    @staticmethod
    def is_date(text: str) -> bool:
        return bool(re.match(r"^\d{2}/\d{2}/\d{4}$", (text or "").strip()))

    @staticmethod
    def is_tda_number(text: str) -> bool:
        return bool(re.match(r"^\d{5}$", (text or "").strip()))

    # ----------------------------- #
    # Selectors                     #
    # ----------------------------- #

    # Parcel tab / input / search
    SEL_PARCEL_TAB = (By.CSS_SELECTOR, "a#ui-id-11, a[href='#TabParcel']")
    SEL_PARCEL_INPUT = (By.CSS_SELECTOR, "input#ParcelID")
    SEL_SEARCH_BTN = (By.CSS_SELECTOR, "a#SearchParcelID")

    # No-record popup OK button
    SEL_NO_RECORD_OK_BTN = (
        By.XPATH,
        "//button[contains(@class,'ui-button') and normalize-space()='OK']",
    )

    # Results markers (IDs)
    RESULT_OWNER_1 = "OwnerLine1"
    RESULT_OWNER_2 = "OwnerLine2"
    RESULT_OWNER_3 = "OwnerLine3"
    RESULT_OWNER_4 = "OwnerLine4"
    RESULT_SALE_AMOUNT_1 = "SaleAmount1"

    RESULT_MARKER_IDS = (
        RESULT_OWNER_1,
        RESULT_OWNER_2,
        RESULT_OWNER_3,
        RESULT_OWNER_4,
        RESULT_SALE_AMOUNT_1,
    )
