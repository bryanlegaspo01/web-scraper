def clean_amount(amount):
    try:
        return float(amount.replace("$", "").replace(",", "").strip())
    except (AttributeError, ValueError, TypeError):
        return 0.0
