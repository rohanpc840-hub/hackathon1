
from validators import (
    is_positive_number,
    is_non_negative_number,
    parse_date,
    is_expired,
    is_near_expiry
)


# ============================================================
# PRODUCT FUNCTIONS
# ============================================================

def add_product(store, product):

    product_id = product.get("product_id")

    if not product_id or product_id in store["products"]:
        return False

    if not product.get("name") or not product.get("category"):
        return False

    if not is_positive_number(product.get("selling_price")):
        return False

    if not is_non_negative_number(product.get("available_qty")):
        return False

    if not is_non_negative_number(product.get("reorder_level")):
        return False

    expiry_date = product.get("expiry_date", "")

    if expiry_date != "" and not parse_date(expiry_date):
        return False

    supplier_id = product.get("supplier_id")

    if supplier_id and supplier_id not in store["suppliers"]:
        return False

    store["products"][product_id] = product.copy()

    return True


def display_products(store):

    return list(store["products"].values())


def search_products(store, query, field="all"):

    results = []
    query = str(query).lower()

    for product in store["products"].values():

        if field == "all":

            fields = [
                product.get("product_id", ""),
                product.get("name", ""),
                product.get("category", ""),
                product.get("supplier_id", "")
            ]

            if any(query in str(value).lower() for value in fields):
                results.append(product)

        elif field in product:

            if query in str(product[field]).lower():
                results.append(product)

    return results


def update_product(store, product_id, updates):

    if product_id not in store["products"]:
        return False

    # Prevent changing the product ID.
    if "product_id" in updates:
        return False

    updated_product = store["products"][product_id].copy()
    updated_product.update(updates)

    if not updated_product.get("name") or not updated_product.get("category"):
        return False

    if not is_positive_number(updated_product.get("selling_price")):
        return False

    if not is_non_negative_number(updated_product.get("available_qty")):
        return False

    if not is_non_negative_number(updated_product.get("reorder_level")):
        return False

    expiry_date = updated_product.get("expiry_date", "")

    if expiry_date != "" and not parse_date(expiry_date):
        return False

    supplier_id = updated_product.get("supplier_id")

    if supplier_id and supplier_id not in store["suppliers"]:
        return False

    store["products"][product_id] = updated_product

    return True


def delete_product(store, product_id):

    if product_id not in store["products"]:
        return False

    # Check purchase history.
    for purchase in store["purchases"]:

        if purchase.get("product_id") == product_id:
            return False

    # Check sales history.
    for sale in store["sales"]:

        for item in sale.get("items", []):

            if item.get("product_id") == product_id:
                return False

    del store["products"][product_id]

    return True


# ============================================================
# SUPPLIER FUNCTIONS
# ============================================================

def add_supplier(store, supplier):

    supplier_id = supplier.get("supplier_id")

    if not supplier_id or supplier_id in store["suppliers"]:
        return False

    if not supplier.get("name"):
        return False

    store["suppliers"][supplier_id] = supplier.copy()

    return True


def display_suppliers(store):

    return list(store["suppliers"].values())


def search_suppliers(store, query):

    results = []
    query = str(query).lower()

    for supplier in store["suppliers"].values():

        if (
            query in str(supplier.get("supplier_id", "")).lower()
            or query in str(supplier.get("name", "")).lower()
        ):
            results.append(supplier)

    return results


def update_supplier(store, supplier_id, updates):

    if supplier_id not in store["suppliers"]:
        return False

    # Prevent changing the supplier ID.
    if "supplier_id" in updates:
        return False

    updated_supplier = store["suppliers"][supplier_id].copy()
    updated_supplier.update(updates)

    if not updated_supplier.get("name"):
        return False

    store["suppliers"][supplier_id] = updated_supplier

    return True


def delete_supplier(store, supplier_id):

    if supplier_id not in store["suppliers"]:
        return False

    # Check whether any product uses this supplier.
    for product in store["products"].values():

        if product.get("supplier_id") == supplier_id:
            return False

    # Check purchase history.
    for purchase in store["purchases"]:

        if purchase.get("supplier_id") == supplier_id:
            return False

    del store["suppliers"][supplier_id]

    return True


# ============================================================
# CUSTOMER FUNCTIONS
# ============================================================

def add_customer(store, customer):

    customer_id = customer.get("customer_id")

    if not customer_id or customer_id in store["customers"]:
        return False

    if not customer.get("name"):
        return False

    store["customers"][customer_id] = customer.copy()

    return True


def display_customers(store):

    return list(store["customers"].values())


def search_customers(store, query):

    results = []
    query = str(query).lower()

    for customer in store["customers"].values():

        if (
            query in str(customer.get("customer_id", "")).lower()
            or query in str(customer.get("name", "")).lower()
        ):
            results.append(customer)

    return results


def update_customer(store, customer_id, updates):

    if customer_id not in store["customers"]:
        return False

    # Prevent changing the customer ID.
    if "customer_id" in updates:
        return False

    updated_customer = store["customers"][customer_id].copy()
    updated_customer.update(updates)

    if not updated_customer.get("name"):
        return False

    store["customers"][customer_id] = updated_customer

    return True


def delete_customer(store, customer_id):

    if customer_id not in store["customers"]:
        return False

    # Check sales history.
    for sale in store["sales"]:

        if sale.get("customer_id") == customer_id:
            return False

    del store["customers"][customer_id]

    return True


# ============================================================
# STOCK AND EXPIRY FUNCTIONS
# ============================================================

def get_low_stock_products(store):

    low_stock = []

    for product in store["products"].values():

        available_qty = product.get("available_qty", 0)
        reorder_level = product.get("reorder_level", 0)

        if available_qty <= reorder_level:
            low_stock.append(product)

    return low_stock


def get_near_expiry_products(store, days=7):

    near_expiry = []

    for product in store["products"].values():

        if is_expired(product) or is_near_expiry(product, days):
            near_expiry.append(product)

    return near_expiry
