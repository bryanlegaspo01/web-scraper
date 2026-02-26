def clean_amount(amount):
    try:
        return float(
            amount.replace("$", "")
                  .replace(",", "")
                  .strip()
        )
    except:
        return 0.0
