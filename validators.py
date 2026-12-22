from datetime import datetime, timedelta
import math


# 1. Check whether a number is positive (finite, non-boolean)
def is_positive_number(value):
    if isinstance(value, bool):
        return False
    try:
        num = float(value)
        return math.isfinite(num) and num > 0
    except (ValueError, TypeError):
        return False


# 2. Check whether a number is non-negative (finite, non-boolean)
def is_non_negative_number(value):
    if isinstance(value, bool):
        return False
    try:
        num = float(value)
        return math.isfinite(num) and num >= 0
    except (ValueError, TypeError):
        return False


# 2b. Check whether a number is a non-negative whole number (for stock/reorder)
def is_non_negative_int(value):
    if isinstance(value, bool):
        return False
    try:
        num = float(value)
        return math.isfinite(num) and num >= 0 and num.is_integer()
    except (ValueError, TypeError):
        return False


# 3. Check whether date is valid and strictly follows YYYY-MM-DD
def parse_date(date_string):
    if not isinstance(date_string, str):
        return False

    cleaned = date_string.strip()
    if len(cleaned) != 10 or cleaned[4] != "-" or cleaned[7] != "-":
        return False

    try:
        datetime.strptime(cleaned, "%Y-%m-%d")
        return True
    except ValueError:
        return False


# 4. Check whether a product has expired (strictly before today)
def is_expired(product):
    expiry_date = product.get("expiry_date", "")

    if not parse_date(expiry_date):
        return False

    expiry = datetime.strptime(expiry_date.strip(), "%Y-%m-%d").date()
    today = datetime.today().date()

    return expiry < today


# 5. Check whether a product is nearing expiry (today through today + days)
def is_near_expiry(product, days=7):
    expiry_date = product.get("expiry_date", "")

    if not parse_date(expiry_date):
        return False

    if isinstance(days, bool) or not isinstance(days, int) or days < 0:
        return False

    expiry = datetime.strptime(expiry_date.strip(), "%Y-%m-%d").date()

    today = datetime.today().date()
    limit_date = today + timedelta(days=days)

    return today <= expiry <= limit_date