def clean_amount(amount):
    try:
        return float(amount.replace("$", "").replace(",", "").strip())
    except (ValueError, AttributeError):
        return 0.0
