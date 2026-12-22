
from datetime import datetime


# 1. Check whether a number is positive
def is_positive_number(value):
    try:
        return float(value) > 0
    except (ValueError, TypeError):
        return False


# 2. Check whether a number is non-negative
def is_non_negative_number(value):
    try:
        return float(value) >= 0
    except (ValueError, TypeError):
        return False


# 3. Check whether date follows YYYY-MM-DD format
def parse_date(date_string):

    if not isinstance(date_string, str):
        return False

    parts = date_string.split("-")

    if len(parts) != 3:
        return False

    year, month, day = parts

    if not (len(year) == 4 and year.isdigit()):
        return False

    if not (len(month) == 2 and month.isdigit()):
        return False

    if not (len(day) == 2 and day.isdigit()):
        return False

    return True


# 4. Check whether a product has expired
def is_expired(product):

    expiry_date = product.get("expiry_date", "")

    if expiry_date == "":
        return False

    if not parse_date(expiry_date):
        return False

    expiry = datetime.strptime(
        expiry_date, "%Y-%m-%d"
    ).date()

    today = datetime.today().date()

    return expiry < today
