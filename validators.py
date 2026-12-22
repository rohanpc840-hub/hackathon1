
from datetime import datetime, timedelta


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


# 3. Check whether date is valid and follows YYYY-MM-DD
def parse_date(date_string):
    if not isinstance(date_string, str):
        return False

    try:
        datetime.strptime(date_string, "%Y-%m-%d")
        return True
    except ValueError:
        return False


# 4. Check whether a product has expired
def is_expired(product):

    expiry_date = product.get("expiry_date", "")

    if not parse_date(expiry_date):
        return False

    expiry = datetime.strptime(expiry_date, "%Y-%m-%d").date()
    today = datetime.today().date()

    return expiry < today


# 5. Check whether a product is nearing expiry
def is_near_expiry(product, days=7):

    expiry_date = product.get("expiry_date", "")

    if not parse_date(expiry_date):
        return False

    if not isinstance(days, int) or days < 0:
        return False

    expiry = datetime.strptime(expiry_date, "%Y-%m-%d").date()

    today = datetime.today().date()
    limit_date = today + timedelta(days=days)

    return today <= expiry <= limit_date
