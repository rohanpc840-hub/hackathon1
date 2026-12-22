"""
GreenBasket - Subpart B: Purchase, Sales & Billing Management
File: module_b_transactions.py

Uses ONLY Python's built-in `datetime` and `functools` modules.
IDLE-compatible and operates strictly on the shared in-memory `store` dict.
"""

from datetime import date, datetime
from functools import reduce


# ---------------------------------------------------------------------------
# Step 1: Configuration Constants (Shared business rules)
# ---------------------------------------------------------------------------

MEMBERSHIP_DISCOUNTS = {
    "Gold": 0.10,     # 10% discount
    "Silver": 0.05,   # 5% discount
    "Regular": 0.00,  # No discount
}

TAX_RATE = 0.05  # 5% GST applied after discount
VALID_RETURN_CONDITIONS = ("Resaleable", "Damaged", "Expired")
DATE_FORMAT = "%Y-%m-%d"


# ---------------------------------------------------------------------------
# Step 2: Custom Exceptions & Validation Helpers
# ---------------------------------------------------------------------------

class TransactionError(Exception):
    """Base exception for all Subpart B transaction errors."""


class ValidationError(TransactionError):
    """Raised when input values (dates, quantities, prices) are invalid."""


class RecordNotFoundError(TransactionError):
    """Raised when a referenced supplier, customer, product, or bill is missing."""


class InsufficientStockError(TransactionError):
    """Raised when requested sale quantity exceeds available stock."""


class ExpiredProductError(TransactionError):
    """Raised when trying to sell an expired product."""


class InvalidStateError(TransactionError):
    """Raised when an operation is disallowed for a bill's current status."""


def _today_str():
    return date.today().strftime(DATE_FORMAT)


def _parse_date(date_str, field_name="Date"):
    cleaned = str(date_str).strip()
    try:
        return datetime.strptime(cleaned, DATE_FORMAT).date()
    except ValueError:
        raise ValidationError(
            f"{field_name} '{cleaned}' is invalid. Expected format: YYYY-MM-DD."
        )


def _validate_positive_int(value, field_name):
    if isinstance(value, bool):
        raise ValidationError(f"{field_name} must be a positive whole number.")
    try:
        parsed_float = float(value)
    except (TypeError, ValueError):
        raise ValidationError(f"{field_name} must be a positive whole number.")
    if not parsed_float.is_integer() or int(parsed_float) <= 0:
        raise ValidationError(f"{field_name} must be a positive whole number.")
    return int(parsed_float)


def _validate_positive_float(value, field_name):
    if isinstance(value, bool):
        raise ValidationError(f"{field_name} must be a positive number.")
    try:
        num = float(value)
    except (TypeError, ValueError):
        raise ValidationError(f"{field_name} must be a positive number.")
    if num <= 0:
        raise ValidationError(f"{field_name} must be greater than 0.")
    return round(num, 2)


def _is_expired(product, as_of=None):
    """
    Returns True if the product has an expiry_date on or before `as_of`.
    Blank / None / 'N/A' values are treated as non-perishable (not expired).
    """
    raw_expiry = str(product.get("expiry_date") or "").strip()
    if raw_expiry == "" or raw_expiry.upper() == "N/A":
        return False
    ref_date = as_of if as_of is not None else date.today()
    expiry_dt = _parse_date(raw_expiry, "Expiry Date")
    return expiry_dt <= ref_date


def _find_key(records, raw_id):
    """Matches an ID exactly first, then falls back to case-insensitive match."""
    target = str(raw_id).strip()
    if target in records:
        return target
    target_upper = target.upper()
    for key in records:
        if str(key).upper() == target_upper:
            return key
    return None


def _find_bill(store, bill_id):
    target_upper = str(bill_id).strip().upper()
    for bill in store["sales"]:
        if str(bill.get("bill_id", "")).upper() == target_upper:
            return bill
    raise RecordNotFoundError(f"Bill '{bill_id}' was not found.")


def _generate_id(prefix, existing_ids):
    """Generates the next sequential ID like PUR001 or BILL001."""
    max_num = 0
    for rec_id in existing_ids:
        text = str(rec_id).strip().upper()
        if text.startswith(prefix):
            suffix = text[len(prefix):]
            if suffix.isdigit():
                max_num = max(max_num, int(suffix))
    return f"{prefix}{max_num + 1:03d}"


def _merge_return_condition(existing, new_condition):
    if not existing or existing == new_condition:
        return new_condition
    parts = [p.strip() for p in existing.split("/") if p.strip()]
    if new_condition not in parts:
        parts.append(new_condition)
    return "/".join(parts)


# ---------------------------------------------------------------------------
# Step 3: Purchase Recording & Stock Increment
# ---------------------------------------------------------------------------

def record_purchase(
    store,
    supplier_id,
    product_id,
    qty_purchased,
    unit_cost,
    purchase_date=None,
    purchase_id=None,
):
    """Records a supplier purchase and adds `qty_purchased` to product stock."""
    sup_key = _find_key(store["suppliers"], supplier_id)
    if sup_key is None:
        raise RecordNotFoundError(f"Supplier '{supplier_id}' does not exist.")

    prod_key = _find_key(store["products"], product_id)
    if prod_key is None:
        raise RecordNotFoundError(f"Product '{product_id}' does not exist.")

    qty = _validate_positive_int(qty_purchased, "Quantity Purchased")
    cost = _validate_positive_float(unit_cost, "Unit Cost")

    p_date_str = purchase_date.strip() if purchase_date and purchase_date.strip() else _today_str()
    _parse_date(p_date_str, "Purchase Date")

    existing_ids = [str(p.get("purchase_id", "")) for p in store["purchases"]]
    if purchase_id and purchase_id.strip():
        final_pid = purchase_id.strip().upper()
        if any(eid.upper() == final_pid for eid in existing_ids):
            raise ValidationError(f"Purchase ID '{final_pid}' already exists.")
    else:
        final_pid = _generate_id("PUR", existing_ids)

    purchase = {
        "purchase_id": final_pid,
        "supplier_id": sup_key,
        "product_id": prod_key,
        "qty_purchased": qty,
        "unit_cost": cost,
        "purchase_date": p_date_str,
    }

    product = store["products"][prod_key]
    current_qty = int(float(product.get("available_qty", 0)))
    product["available_qty"] = current_qty + qty
    store["purchases"].append(purchase)

    return purchase


# ---------------------------------------------------------------------------
# Step 4: Bill Pricing Calculation
# ---------------------------------------------------------------------------

def _calculate_bill_totals(items, membership_type):
    """Returns (subtotal, discount, tax, final_amount)."""
    subtotal = round(
        reduce(
            lambda total, item: total + (int(item["qty"]) * float(item["unit_price"])),
            items,
            0.0,
        ),
        2,
    )
    tier = str(membership_type or "Regular").strip().title()
    discount_rate = MEMBERSHIP_DISCOUNTS.get(tier, 0.0)
    discount = round(subtotal * discount_rate, 2)
    taxable_amount = subtotal - discount
    tax = round(taxable_amount * TAX_RATE, 2)
    final_amount = round(taxable_amount + tax, 2)
    return subtotal, discount, tax, final_amount


# ---------------------------------------------------------------------------
# Step 5: Sales Billing (Two-Pass Validation & Stock Deduction)
# ---------------------------------------------------------------------------

def create_sale_bill(store, customer_id, cart_items, sale_date=None, bill_id=None):
    """
    Creates a multi-item sales bill after validating stock, expiry, and prices.
    `cart_items` format: [{"product_id": "P001", "qty": 2}, ...] or [("P001", 2), ...]
    """
    cust_key = _find_key(store["customers"], customer_id)
    if cust_key is None:
        raise RecordNotFoundError(f"Customer '{customer_id}' does not exist.")

    if not cart_items:
        raise ValidationError("Cannot create a bill with an empty cart.")

    s_date_str = sale_date.strip() if sale_date and sale_date.strip() else _today_str()
    _parse_date(s_date_str, "Sale Date")

    existing_bill_ids = [str(b.get("bill_id", "")) for b in store["sales"]]
    if bill_id and bill_id.strip():
        final_bill_id = bill_id.strip().upper()
        if any(eid.upper() == final_bill_id for eid in existing_bill_ids):
            raise ValidationError(f"Bill ID '{final_bill_id}' already exists.")
    else:
        final_bill_id = _generate_id("BILL", existing_bill_ids)

    # Pass 1: Merge duplicate products and validate everything before changing stock
    merged_qty = {}
    for entry in cart_items:
        if isinstance(entry, dict):
            raw_prod_id = entry.get("product_id", "")
            raw_qty = entry.get("qty", 0)
        elif isinstance(entry, (tuple, list)) and len(entry) == 2:
            raw_prod_id, raw_qty = entry
        else:
            raise ValidationError("Each cart entry must have a product_id and qty.")

        prod_key = _find_key(store["products"], str(raw_prod_id))
        if prod_key is None:
            raise RecordNotFoundError(f"Product '{raw_prod_id}' is unavailable / not found.")

        qty = _validate_positive_int(raw_qty, f"Quantity for {prod_key}")
        merged_qty[prod_key] = merged_qty.get(prod_key, 0) + qty

    bill_items = []
    for prod_key, total_req_qty in merged_qty.items():
        product = store["products"][prod_key]
        prod_name = product.get("name", prod_key)

        if _is_expired(product):
            raise ExpiredProductError(
                f"Cannot sell '{prod_name}' ({prod_key}): expired on "
                f"{product.get('expiry_date')}."
            )

        unit_price = _validate_positive_float(
            product.get("selling_price", 0),
            f"Selling Price for {prod_key}",
        )

        available_qty = int(float(product.get("available_qty", 0)))
        if available_qty <= 0:
            raise InsufficientStockError(f"'{prod_name}' ({prod_key}) is out of stock.")
        if total_req_qty > available_qty:
            raise InsufficientStockError(
                f"Insufficient stock for '{prod_name}' ({prod_key}). "
                f"Requested: {total_req_qty}, Available: {available_qty}."
            )

        bill_items.append({
            "product_id": prod_key,
            "qty": total_req_qty,
            "unit_price": unit_price,
            "return_condition": "",
            "returned_qty": 0,
        })

    # Pass 2: Calculate totals, save bill, and deduct stock
    membership_type = store["customers"][cust_key].get("membership_type", "Regular")
    subtotal, discount, tax, final_amount = _calculate_bill_totals(
        bill_items, membership_type
    )

    bill = {
        "bill_id": final_bill_id,
        "customer_id": cust_key,
        "sale_date": s_date_str,
        "status": "Completed",
        "subtotal": subtotal,
        "discount": discount,
        "tax": tax,
        "final_amount": final_amount,
        "refund_amount": 0.0,
        "items": bill_items,
    }

    for item in bill_items:
        product = store["products"][item["product_id"]]
        product["available_qty"] = int(float(product["available_qty"])) - item["qty"]

    store["sales"].append(bill)
    return bill


# ---------------------------------------------------------------------------
# Step 6: Cancellations & Item Returns
# ---------------------------------------------------------------------------

def cancel_sale_bill(store, bill_id, item_condition="Resaleable"):
    """
    Cancels an entire bill and restores remaining unreturned stock only when
    `item_condition == 'Resaleable'` and the product is not expired.
    """
    bill = _find_bill(store, bill_id)

    if bill["status"] == "Cancelled":
        raise InvalidStateError(f"Bill '{bill['bill_id']}' is already Cancelled.")

    condition = str(item_condition).strip().title()
    if condition not in VALID_RETURN_CONDITIONS:
        raise ValidationError(
            f"Return condition must be one of: {', '.join(VALID_RETURN_CONDITIONS)}."
        )

    restocked = []
    not_restocked = []

    for item in bill["items"]:
        sold_qty = int(item["qty"])
        already_returned = int(item.get("returned_qty", 0))
        remaining_qty = sold_qty - already_returned
        if remaining_qty <= 0:
            continue

        item["returned_qty"] = sold_qty
        item["return_condition"] = _merge_return_condition(
            item.get("return_condition", ""), condition
        )

        prod_key = item["product_id"]
        product = store["products"].get(prod_key)

        if condition != "Resaleable":
            not_restocked.append(f"{prod_key} ({remaining_qty} - {condition})")
        elif product is None:
            not_restocked.append(f"{prod_key} ({remaining_qty} - product deleted)")
        elif _is_expired(product):
            not_restocked.append(f"{prod_key} ({remaining_qty} - expired)")
        else:
            product["available_qty"] = int(float(product["available_qty"])) + remaining_qty
            restocked.append(f"{prod_key} (+{remaining_qty})")

    prev_refund = float(bill.get("refund_amount", 0.0))
    refund_now = round(float(bill["final_amount"]) - prev_refund, 2)
    bill["refund_amount"] = round(float(bill["final_amount"]), 2)
    bill["status"] = "Cancelled"

    return {
        "bill_id": bill["bill_id"],
        "status": bill["status"],
        "refund_amount": refund_now,
        "restocked": restocked,
        "not_restocked": not_restocked,
    }


def return_sale_item(store, bill_id, product_id, qty_to_return, return_condition):
    """
    Records a partial or full return of one product from a bill.
    Restores stock only when return_condition is 'Resaleable' and not expired.
    """
    bill = _find_bill(store, bill_id)

    if bill["status"] == "Cancelled":
        raise InvalidStateError(
            f"Bill '{bill['bill_id']}' is Cancelled; cannot return individual items."
        )

    condition = str(return_condition).strip().title()
    if condition not in VALID_RETURN_CONDITIONS:
        raise ValidationError(
            f"Return condition must be one of: {', '.join(VALID_RETURN_CONDITIONS)}."
        )

    qty = _validate_positive_int(qty_to_return, "Quantity to Return")

    target_prod = _find_key(store["products"], product_id)
    target_upper = (target_prod or product_id).strip().upper()

    matched_item = None
    for item in bill["items"]:
        if str(item["product_id"]).upper() == target_upper:
            matched_item = item
            break

    if matched_item is None:
        raise RecordNotFoundError(
            f"Product '{product_id}' was not found in bill '{bill['bill_id']}'."
        )

    sold_qty = int(matched_item["qty"])
    already_returned = int(matched_item.get("returned_qty", 0))
    returnable_qty = sold_qty - already_returned

    if qty > returnable_qty:
        raise ValidationError(
            f"Cannot return {qty} unit(s) of {matched_item['product_id']}. "
            f"Only {returnable_qty} unit(s) remain returnable."
        )

    matched_item["returned_qty"] = already_returned + qty
    matched_item["return_condition"] = _merge_return_condition(
        matched_item.get("return_condition", ""), condition
    )

    # Calculate proportional refund (includes discount and tax share)
    subtotal = float(bill["subtotal"])
    prev_refund = float(bill.get("refund_amount", 0.0))
    all_returned = all(
        int(it.get("returned_qty", 0)) >= int(it["qty"]) for it in bill["items"]
    )

    if all_returned:
        refund_now = round(float(bill["final_amount"]) - prev_refund, 2)
    else:
        item_gross = qty * float(matched_item["unit_price"])
        ratio = (item_gross / subtotal) if subtotal > 0 else 0.0
        net_refund = (
            item_gross
            - (float(bill["discount"]) * ratio)
            + (float(bill["tax"]) * ratio)
        )
        refund_now = round(net_refund, 2)

    bill["refund_amount"] = round(prev_refund + refund_now, 2)
    bill["status"] = "Returned"

    restocked_qty = 0
    note = "Restocked to inventory."
    prod_key = matched_item["product_id"]
    product = store["products"].get(prod_key)

    if condition != "Resaleable":
        note = f"Not restocked (condition: {condition})."
    elif product is None:
        note = "Not restocked (product record no longer exists)."
    elif _is_expired(product):
        note = f"Not restocked (product expired on {product.get('expiry_date')})."
    else:
        product["available_qty"] = int(float(product["available_qty"])) + qty
        restocked_qty = qty

    return {
        "bill_id": bill["bill_id"],
        "product_id": prod_key,
        "qty_returned": qty,
        "return_condition": condition,
        "restocked_qty": restocked_qty,
        "refund_amount": refund_now,
        "note": note,
    }


# ---------------------------------------------------------------------------
# Step 7: Customer Bills & Supplier Purchase Summaries
# ---------------------------------------------------------------------------

def format_customer_bill(store, bill_id):
    """Returns a formatted, IDLE-friendly text receipt for a given bill."""
    bill = _find_bill(store, bill_id)
    customer = store["customers"].get(bill["customer_id"], {})
    cust_name = customer.get("name", "Unknown Customer")
    membership = customer.get("membership_type", "Regular")
    discount_pct = int(MEMBERSHIP_DISCOUNTS.get(str(membership).title(), 0.0) * 100)
    tax_pct = int(TAX_RATE * 100)

    lines = [
        "=" * 74,
        "                 GREENBASKET GROCERY STORE - SALES BILL",
        "=" * 74,
        f"Bill ID     : {bill['bill_id']:<20} Date       : {bill['sale_date']}",
        f"Customer ID : {bill['customer_id']:<20} Status     : {bill['status']}",
        f"Customer    : {cust_name:<20} Membership : {membership} ({discount_pct}% off)",
        "-" * 74,
        f"{'ID':<7} {'Product Name':<22} {'Qty':>5} {'Rate':>9} {'Amount':>10} {'Return Info':<16}",
        "-" * 74,
    ]

    for item in bill["items"]:
        prod_id = item["product_id"]
        prod_name = store["products"].get(prod_id, {}).get("name", "Unknown")[:22]
        qty = int(item["qty"])
        rate = float(item["unit_price"])
        line_amt = qty * rate
        ret_qty = int(item.get("returned_qty", 0))
        cond = item.get("return_condition", "")
        ret_info = f"{ret_qty} ({cond})" if ret_qty > 0 else "-"
        lines.append(
            f"{prod_id:<7} {prod_name:<22} {qty:>5} {rate:>9.2f} {line_amt:>10.2f} {ret_info:<16}"
        )

    refund_amt = float(bill.get("refund_amount", 0.0))
    lines.extend([
        "-" * 74,
        f"{'Subtotal':>55} : Rs. {float(bill['subtotal']):>9.2f}",
        f"{f'Discount ({discount_pct}%)':>55} : -Rs.{float(bill['discount']):>9.2f}",
        f"{f'Tax / GST ({tax_pct}%)':>55} : Rs. {float(bill['tax']):>9.2f}",
        f"{'Final Bill Amount':>55} : Rs. {float(bill['final_amount']):>9.2f}",
    ])

    if refund_amt > 0 or bill["status"] in ("Cancelled", "Returned"):
        net_amt = round(float(bill["final_amount"]) - refund_amt, 2)
        lines.append(f"{'Total Refunded':>55} : -Rs.{refund_amt:>9.2f}")
        lines.append(f"{'Net Retained Amount':>55} : Rs. {net_amt:>9.2f}")

    lines.append("=" * 74)
    return "\n".join(lines)


def format_supplier_purchase_summary(store, supplier_id=None):
    """Groups supplier purchases using a plain dictionary and formats a report."""
    grouped = {}

    filter_key = None
    if supplier_id and supplier_id.strip():
        filter_key = _find_key(store["suppliers"], supplier_id)
        if filter_key is None:
            raise RecordNotFoundError(f"Supplier '{supplier_id}' does not exist.")

    for purchase in store["purchases"]:
        sid = purchase.get("supplier_id", "")
        if filter_key is None or sid == filter_key:
            grouped.setdefault(sid, []).append(purchase)

    if not grouped:
        if filter_key:
            return f"No purchase records found for supplier '{filter_key}'."
        return "No purchase records found."

    lines = [
        "=" * 78,
        "                   GREENBASKET - SUPPLIER PURCHASE SUMMARY",
        "=" * 78,
    ]

    grand_total = 0.0
    grand_units = 0

    for sid in sorted(grouped.keys()):
        sup_name = store["suppliers"].get(sid, {}).get("name", "Unknown Supplier")
        records = grouped[sid]
        lines.append(f"\nSupplier: {sup_name} ({sid})")
        lines.append("-" * 78)
        lines.append(
            f"{'Pur.ID':<8} {'Date':<12} {'Prod.ID':<8} {'Product Name':<20} "
            f"{'Qty':>5} {'Cost':>9} {'Total':>11}"
        )
        lines.append("-" * 78)

        for rec in records:
            pid = rec["product_id"]
            p_name = store["products"].get(pid, {}).get("name", "Unknown")[:20]
            qty = int(rec["qty_purchased"])
            cost = float(rec["unit_cost"])
            line_total = round(qty * cost, 2)
            lines.append(
                f"{rec['purchase_id']:<8} {rec['purchase_date']:<12} {pid:<8} "
                f"{p_name:<20} {qty:>5} {cost:>9.2f} {line_total:>11.2f}"
            )

        sup_units = reduce(lambda a, r: a + int(r["qty_purchased"]), records, 0)
        sup_total = round(
            reduce(
                lambda a, r: a + int(r["qty_purchased"]) * float(r["unit_cost"]),
                records,
                0.0,
            ),
            2,
        )
        grand_units += sup_units
        grand_total = round(grand_total + sup_total, 2)
        lines.append("-" * 78)
        lines.append(
            f"Orders: {len(records):<4} | Total Units: {sup_units:<6} "
            f"| Supplier Expenditure: Rs. {sup_total:>10.2f}"
        )

    if filter_key is None:
        lines.extend([
            "\n" + "=" * 78,
            f"GRAND TOTAL  | Total Units: {grand_units:<6} "
            f"| Total Expenditure: Rs. {grand_total:>10.2f}",
            "=" * 78,
        ])
    else:
        lines.append("=" * 78)

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Step 8: Interactive Menu Loop (IDLE-Friendly)
# ---------------------------------------------------------------------------

def _display_products_brief(store):
    print("\n--- Available Products ---")
    print(f"{'ID':<7} {'Name':<22} {'Price':>9} {'Stock':>6} {'Expiry':<12} {'Status'}")
    print("-" * 72)
    for pid, prod in store["products"].items():
        name = str(prod.get("name", ""))[:22]
        price = float(prod.get("selling_price", 0))
        stock = int(float(prod.get("available_qty", 0)))
        exp = str(prod.get("expiry_date") or "N/A")
        try:
            expired = _is_expired(prod)
        except ValidationError:
            expired = False
        if expired:
            status = "EXPIRED"
        elif stock <= 0:
            status = "OUT OF STOCK"
        else:
            status = "SALEABLE"
        print(f"{pid:<7} {name:<22} {price:>9.2f} {stock:>6} {exp:<12} {status}")
    print("-" * 72)


def _display_sales_list(store):
    if not store["sales"]:
        print("\nNo sales bills recorded yet.")
        return
    print("\n--- Sales Bills ---")
    print(f"{'Bill ID':<10} {'Date':<12} {'Cust.ID':<9} {'Status':<11} {'Final Amt':>10} {'Refunded':>10}")
    print("-" * 68)
    for bill in store["sales"]:
        print(
            f"{bill['bill_id']:<10} {bill['sale_date']:<12} {bill['customer_id']:<9} "
            f"{bill['status']:<11} {float(bill['final_amount']):>10.2f} "
            f"{float(bill.get('refund_amount', 0.0)):>10.2f}"
        )
    print("-" * 68)


def _prompt_purchase(store, on_change):
    print("\nSuppliers:", ", ".join(store["suppliers"].keys()) or "None")
    sup_id = input("Enter Supplier ID: ").strip()
    _display_products_brief(store)
    prod_id = input("Enter Product ID: ").strip()
    qty = input("Enter Quantity Purchased: ").strip()
    cost = input("Enter Unit Cost (Rs.): ").strip()
    p_date = input(f"Enter Purchase Date YYYY-MM-DD [Enter for {_today_str()}]: ").strip()
    p_id = input("Enter Purchase ID [Enter to auto-generate]: ").strip()

    purchase = record_purchase(
        store,
        supplier_id=sup_id,
        product_id=prod_id,
        qty_purchased=qty,
        unit_cost=cost,
        purchase_date=p_date or None,
        purchase_id=p_id or None,
    )
    new_stock = store["products"][purchase["product_id"]]["available_qty"]
    print(
        f"\n[OK] Purchase {purchase['purchase_id']} recorded. "
        f"Updated stock for {purchase['product_id']}: {new_stock}"
    )
    if on_change:
        on_change(store)


def _prompt_sale_bill(store, on_change):
    print("\nCustomers:", ", ".join(
        f"{cid} ({c.get('name', '')}, {c.get('membership_type', 'Regular')})"
        for cid, c in store["customers"].items()
    ) or "None")
    cust_id = input("Enter Customer ID: ").strip()
    cust_key = _find_key(store["customers"], cust_id)
    if cust_key is None:
        raise RecordNotFoundError(f"Customer '{cust_id}' does not exist.")

    _display_products_brief(store)
    cart = []
    planned_qty = {}

    while True:
        prod_id = input("Enter Product ID to add (or 'done' to checkout): ").strip()
        if prod_id.lower() == "done":
            break

        prod_key = _find_key(store["products"], prod_id)
        if prod_key is None:
            print(f"[Error] Product '{prod_id}' not found. Try again.")
            continue

        product = store["products"][prod_key]
        try:
            if _is_expired(product):
                print(
                    f"[Blocked] '{product['name']}' expired on "
                    f"{product.get('expiry_date')} and cannot be sold."
                )
                continue
        except ValidationError as exc:
            print(f"[Error] {exc}")
            continue

        avail = int(float(product.get("available_qty", 0))) - planned_qty.get(prod_key, 0)
        if avail <= 0:
            print(f"[Blocked] No remaining stock available for '{product['name']}'.")
            continue

        raw_qty = input(f"Enter quantity for '{product['name']}' (max {avail}): ").strip()
        try:
            qty = _validate_positive_int(raw_qty, "Quantity")
        except ValidationError as exc:
            print(f"[Error] {exc}")
            continue

        if qty > avail:
            print(f"[Blocked] Only {avail} unit(s) available for sale.")
            continue

        cart.append({"product_id": prod_key, "qty": qty})
        planned_qty[prod_key] = planned_qty.get(prod_key, 0) + qty
        print(f"  + Added {qty} x {product['name']} ({prod_key})")

    if not cart:
        print("Bill cancelled: no items added.")
        return

    s_date = input(f"Enter Sale Date YYYY-MM-DD [Enter for {_today_str()}]: ").strip()
    b_id = input("Enter Bill ID [Enter to auto-generate]: ").strip()
    confirm = input("Confirm and finalize sale? (y/n): ").strip().lower()
    if confirm != "y":
        print("Bill discarded. Inventory unchanged.")
        return

    bill = create_sale_bill(
        store,
        customer_id=cust_key,
        cart_items=cart,
        sale_date=s_date or None,
        bill_id=b_id or None,
    )
    print("\n" + format_customer_bill(store, bill["bill_id"]))
    if on_change:
        on_change(store)


def _prompt_cancel_bill(store, on_change):
    _display_sales_list(store)
    bill_id = input("Enter Bill ID to cancel: ").strip()
    cond = input(
        "Item return condition (Resaleable / Damaged / Expired) [Resaleable]: "
    ).strip() or "Resaleable"

    result = cancel_sale_bill(store, bill_id, item_condition=cond)
    print(f"\n[OK] Bill {result['bill_id']} cancelled. Refund: Rs. {result['refund_amount']:.2f}")
    if result["restocked"]:
        print("  Restocked     :", ", ".join(result["restocked"]))
    if result["not_restocked"]:
        print("  Not restocked :", ", ".join(result["not_restocked"]))
    if on_change:
        on_change(store)


def _prompt_return_item(store, on_change):
    _display_sales_list(store)
    bill_id = input("Enter Bill ID: ").strip()
    print("\n" + format_customer_bill(store, bill_id))
    prod_id = input("Enter Product ID to return: ").strip()
    qty = input("Enter Quantity to return: ").strip()
    cond = input("Return condition (Resaleable / Damaged / Expired): ").strip()

    result = return_sale_item(store, bill_id, prod_id, qty, cond)
    print(
        f"\n[OK] Returned {result['qty_returned']} x {result['product_id']} "
        f"from {result['bill_id']}."
    )
    print(f"  Refund Amount : Rs. {result['refund_amount']:.2f}")
    print(f"  Inventory     : {result['note']} (+{result['restocked_qty']})")
    if on_change:
        on_change(store)


def menu_transactions(store, on_change=None):
    """Interactive menu loop for Subpart B."""
    while True:
        print("\n" + "=" * 46)
        print("  MODULE B: PURCHASES, SALES & BILLING")
        print("=" * 46)
        print("  1. Record Supplier Purchase (Restock)")
        print("  2. Create Sales Bill (Multi-Item)")
        print("  3. Cancel Entire Sale Bill")
        print("  4. Return Sale Item (Partial or Full)")
        print("  5. View Customer Bill (Receipt)")
        print("  6. View Supplier Purchase Summary")
        print("  7. List All Sales Bills")
        print("  0. Back to Main Menu")
        print("-" * 46)

        choice = input("Select option (0-7): ").strip()

        try:
            if choice == "1":
                _prompt_purchase(store, on_change)
            elif choice == "2":
                _prompt_sale_bill(store, on_change)
            elif choice == "3":
                _prompt_cancel_bill(store, on_change)
            elif choice == "4":
                _prompt_return_item(store, on_change)
            elif choice == "5":
                _display_sales_list(store)
                bill_id = input("Enter Bill ID to view: ").strip()
                print("\n" + format_customer_bill(store, bill_id))
            elif choice == "6":
                sup_id = input("Enter Supplier ID [Enter for ALL]: ").strip()
                print("\n" + format_supplier_purchase_summary(store, sup_id or None))
            elif choice == "7":
                _display_sales_list(store)
            elif choice == "0":
                break
            else:
                print("[Invalid] Please enter a number between 0 and 7.")
        except TransactionError as exc:
            print(f"\n[Error] {exc}")
        except KeyboardInterrupt:
            print("\nOperation cancelled by user.")


# Alias matching the ground-rules naming convention in the team plan
run_module_b = menu_transactions


# ---------------------------------------------------------------------------
# Standalone Test Mode (Press F5 in IDLE to test Subpart B by itself)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    sample_store = {
        "suppliers": {
            "S001": {
                "supplier_id": "S001",
                "name": "FreshFarm Distributors",
                "contact": "9800011122",
                "address": "Yeshwanthpur Market, Bengaluru",
                "supplied_categories": "Grains, Dairy",
            },
            "S002": {
                "supplier_id": "S002",
                "name": "Sunrise Bakery Supply",
                "contact": "9800033344",
                "address": "Indiranagar, Bengaluru",
                "supplied_categories": "Bakery",
            },
        },
        "products": {
            "P001": {
                "product_id": "P001",
                "name": "Basmati Rice",
                "category": "Grains",
                "unit": "kg",
                "selling_price": 120.0,
                "available_qty": 20,
                "reorder_level": 5,
                "expiry_date": "",
                "supplier_id": "S001",
            },
            "P002": {
                "product_id": "P002",
                "name": "Fresh Milk 1L",
                "category": "Dairy",
                "unit": "pack",
                "selling_price": 60.0,
                "available_qty": 10,
                "reorder_level": 4,
                "expiry_date": "2027-01-15",
                "supplier_id": "S001",
            },
            "P003": {
                "product_id": "P003",
                "name": "Greek Yogurt",
                "category": "Dairy",
                "unit": "cup",
                "selling_price": 80.0,
                "available_qty": 8,
                "reorder_level": 3,
                "expiry_date": "2026-11-01",
                "supplier_id": "S001",
            },
            "P004": {
                "product_id": "P004",
                "name": "Brown Bread",
                "category": "Bakery",
                "unit": "loaf",
                "selling_price": 45.0,
                "available_qty": 3,
                "reorder_level": 5,
                "expiry_date": "2026-12-30",
                "supplier_id": "S002",
            },
        },
        "customers": {
            "C001": {
                "customer_id": "C001",
                "name": "Aarav Rao",
                "contact": "9876543210",
                "membership_type": "Gold",
            },
            "C002": {
                "customer_id": "C002",
                "name": "Meera Nair",
                "contact": "9123456780",
                "membership_type": "Regular",
            },
        },
        "purchases": [
            {
                "purchase_id": "PUR001",
                "supplier_id": "S001",
                "product_id": "P001",
                "qty_purchased": 20,
                "unit_cost": 90.0,
                "purchase_date": "2026-12-10",
            }
        ],
        "sales": [],
    }

    print("Running Module B standalone with sample data...")
    menu_transactions(sample_store)