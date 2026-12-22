"""
GreenBasket - Subpart D (Part 1): CSV & JSON Data Storage
File: module_d_storage.py

Uses ONLY Python standard library modules (`csv`, `json`, `os`).
Casts numeric fields to int/float on load so Part B and Part C always
receive valid numeric types from disk.
"""

import csv
import json
import os


DEFAULT_DATA_DIR = "data"

PRODUCT_FIELDS = [
    "product_id",
    "name",
    "category",
    "unit",
    "selling_price",
    "available_qty",
    "reorder_level",
    "expiry_date",
    "supplier_id",
]

SUPPLIER_FIELDS = [
    "supplier_id",
    "name",
    "contact",
    "address",
    "supplied_categories",
]

CUSTOMER_FIELDS = [
    "customer_id",
    "name",
    "contact",
    "membership_type",
]


def _file_paths(data_dir=DEFAULT_DATA_DIR):
    return {
        "products": os.path.join(data_dir, "products.csv"),
        "suppliers": os.path.join(data_dir, "suppliers.csv"),
        "customers": os.path.join(data_dir, "customers.csv"),
        "purchases": os.path.join(data_dir, "purchases.json"),
        "sales": os.path.join(data_dir, "sales.json"),
    }


def _to_int(value, default=0):
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def _to_float(value, default=0.0):
    try:
        return round(float(value), 2)
    except (TypeError, ValueError):
        return default


def _clean_expiry(value):
    """Keeps YYYY-MM-DD strings and normalizes blank/N/A to '' for Part B & C."""
    text = str(value or "").strip()
    if text.upper() == "N/A":
        return ""
    return text


def ensure_data_files(data_dir=DEFAULT_DATA_DIR):
    """Creates the data folder and empty CSV/JSON files if they do not exist."""
    os.makedirs(data_dir, exist_ok=True)
    paths = _file_paths(data_dir)

    csv_specs = [
        (paths["products"], PRODUCT_FIELDS),
        (paths["suppliers"], SUPPLIER_FIELDS),
        (paths["customers"], CUSTOMER_FIELDS),
    ]
    for filepath, headers in csv_specs:
        if not os.path.exists(filepath):
            with open(filepath, "w", newline="", encoding="utf-8") as fh:
                writer = csv.DictWriter(fh, fieldnames=headers)
                writer.writeheader()

    for json_key in ("purchases", "sales"):
        filepath = paths[json_key]
        if not os.path.exists(filepath):
            with open(filepath, "w", encoding="utf-8") as fh:
                json.dump([], fh, indent=2)


def _load_products_csv(filepath):
    products = {}
    if not os.path.exists(filepath):
        return products
    with open(filepath, "r", newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            pid = str(row.get("product_id", "")).strip()
            if not pid:
                continue
            products[pid] = {
                "product_id": pid,
                "name": str(row.get("name", "")).strip(),
                "category": str(row.get("category", "")).strip(),
                "unit": str(row.get("unit", "")).strip(),
                "selling_price": _to_float(row.get("selling_price", 0.0)),
                "available_qty": _to_int(row.get("available_qty", 0)),
                "reorder_level": _to_int(row.get("reorder_level", 0)),
                "expiry_date": _clean_expiry(row.get("expiry_date", "")),
                "supplier_id": str(row.get("supplier_id", "")).strip(),
            }
    return products


def _load_suppliers_csv(filepath):
    suppliers = {}
    if not os.path.exists(filepath):
        return suppliers
    with open(filepath, "r", newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            sid = str(row.get("supplier_id", "")).strip()
            if not sid:
                continue
            suppliers[sid] = {
                "supplier_id": sid,
                "name": str(row.get("name", "")).strip(),
                "contact": str(row.get("contact", "")).strip(),
                "address": str(row.get("address", "")).strip(),
                "supplied_categories": str(row.get("supplied_categories", "")).strip(),
            }
    return suppliers


def _load_customers_csv(filepath):
    customers = {}
    if not os.path.exists(filepath):
        return customers
    with open(filepath, "r", newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            cid = str(row.get("customer_id", "")).strip()
            if not cid:
                continue
            customers[cid] = {
                "customer_id": cid,
                "name": str(row.get("name", "")).strip(),
                "contact": str(row.get("contact", "")).strip(),
                "membership_type": str(row.get("membership_type", "Regular")).strip() or "Regular",
            }
    return customers


def _load_purchases_json(filepath):
    if not os.path.exists(filepath):
        return []
    with open(filepath, "r", encoding="utf-8") as fh:
        raw = json.load(fh)
    if not isinstance(raw, list):
        return []

    purchases = []
    for rec in raw:
        if not isinstance(rec, dict):
            continue
        purchases.append({
            "purchase_id": str(rec.get("purchase_id", "")).strip(),
            "supplier_id": str(rec.get("supplier_id", "")).strip(),
            "product_id": str(rec.get("product_id", "")).strip(),
            "qty_purchased": _to_int(rec.get("qty_purchased", 0)),
            "unit_cost": _to_float(rec.get("unit_cost", 0.0)),
            "purchase_date": str(rec.get("purchase_date", "")).strip(),
        })
    return purchases


def _load_sales_json(filepath):
    if not os.path.exists(filepath):
        return []
    with open(filepath, "r", encoding="utf-8") as fh:
        raw = json.load(fh)
    if not isinstance(raw, list):
        return []

    sales = []
    for bill in raw:
        if not isinstance(bill, dict):
            continue

        normalized_items = []
        for item in bill.get("items", []):
            if not isinstance(item, dict):
                continue
            normalized_items.append({
                "product_id": str(item.get("product_id", "")).strip(),
                "qty": _to_int(item.get("qty", 0)),
                "unit_price": _to_float(item.get("unit_price", 0.0)),
                "return_condition": str(item.get("return_condition", "")).strip(),
            })

        normalized_returned = []
        for r_item in bill.get("returned_items", []):
            if not isinstance(r_item, dict):
                continue
            normalized_returned.append({
                "product_id": str(r_item.get("product_id", "")).strip(),
                "qty": _to_int(r_item.get("qty", 0)),
                "unit_price": _to_float(r_item.get("unit_price", 0.0)),
                "return_condition": str(r_item.get("return_condition", "")).strip(),
            })

        entry = {
            "bill_id": str(bill.get("bill_id", "")).strip(),
            "customer_id": str(bill.get("customer_id", "")).strip(),
            "sale_date": str(bill.get("sale_date", "")).strip(),
            "status": str(bill.get("status", "Completed")).strip() or "Completed",
            "subtotal": _to_float(bill.get("subtotal", 0.0)),
            "discount": _to_float(bill.get("discount", 0.0)),
            "tax": _to_float(bill.get("tax", 0.0)),
            "final_amount": _to_float(bill.get("final_amount", 0.0)),
            "refund_amount": _to_float(bill.get("refund_amount", 0.0)),
            "items": normalized_items,
            "returned_items": normalized_returned,
        }
        if "discount_rate" in bill:
            entry["discount_rate"] = float(bill["discount_rate"])
        sales.append(entry)

    return sales


def load_all_data(data_dir=DEFAULT_DATA_DIR):
    """
    Loads all CSV and JSON files into the shared `store` dict on startup.
    Creates missing files automatically.
    """
    ensure_data_files(data_dir)
    paths = _file_paths(data_dir)
    return {
        "products": _load_products_csv(paths["products"]),
        "suppliers": _load_suppliers_csv(paths["suppliers"]),
        "customers": _load_customers_csv(paths["customers"]),
        "purchases": _load_purchases_json(paths["purchases"]),
        "sales": _load_sales_json(paths["sales"]),
    }


def save_all_data(store, data_dir=DEFAULT_DATA_DIR):
    """Saves all in-memory records back to CSV and JSON files."""
    os.makedirs(data_dir, exist_ok=True)
    paths = _file_paths(data_dir)

    with open(paths["products"], "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh, fieldnames=PRODUCT_FIELDS, extrasaction="ignore"
        )
        writer.writeheader()
        for pid in sorted(store.get("products", {}).keys()):
            row = dict(store["products"][pid])
            row["expiry_date"] = _clean_expiry(row.get("expiry_date", ""))
            writer.writerow(row)

    with open(paths["suppliers"], "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh, fieldnames=SUPPLIER_FIELDS, extrasaction="ignore"
        )
        writer.writeheader()
        for sid in sorted(store.get("suppliers", {}).keys()):
            writer.writerow(store["suppliers"][sid])

    with open(paths["customers"], "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh, fieldnames=CUSTOMER_FIELDS, extrasaction="ignore"
        )
        writer.writeheader()
        for cid in sorted(store.get("customers", {}).keys()):
            writer.writerow(store["customers"][cid])

    with open(paths["purchases"], "w", encoding="utf-8") as fh:
        json.dump(store.get("purchases", []), fh, indent=2)

    with open(paths["sales"], "w", encoding="utf-8") as fh:
        json.dump(store.get("sales", []), fh, indent=2)
