import dateparser


# =========================
# NORMALIZE DATE
# =========================

def normalize_date(date_text):

    parsed_date = dateparser.parse(
        date_text
    )

    if parsed_date is None:

        return None

    return parsed_date.isoformat()