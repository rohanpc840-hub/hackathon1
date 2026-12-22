"""
GreenBasket - Subpart D (Part 2): Store Reports & Export
File: module_d_reports.py

Uses ONLY Python standard library modules (`os`, `datetime`).
Matches Part B and Part C rules:
- Cancelled bills are excluded from sales revenue and units sold.
- Expired products (expiry_date < today) are excluded from saleable stock.
"""

import os
from datetime import date, datetime


DATE_FORMAT = "%Y-%m-%d"


# ---------------------------------------------------------------------------
# Internal Read-Only Helpers
# ---------------------------------------------------------------------------

def _parse_expiry(expiry_str):
    text = str(expiry_str or "").strip()
    if not text or text.upper() == "N/A":
        return None
    try:
        return datetime.strptime(text, DATE_FORMAT).date()
    except ValueError:
        return None


def _is_cancelled(bill):
    return str(bill.get("status", "")).strip().casefold() == "cancelled"


def _valid_sales(store):
    return [b for b in store.get("sales", []) if not _is_cancelled(b)]


def _find_key(records, raw_id):
    target = str(raw_id).strip()
    if target in records:
        return target
    target_upper = target.upper()
    for key in records:
        if str(key).upper() == target_upper:
            return key
    return None


def _stock_and_expiry_breakdown(store, near_expiry_days=7):
    today = date.today()
    low_stock = []
    near_expiry = []
    expired = []
    saleable_units = 0
    saleable_value = 0.0

    for pid in sorted(store.get("products", {}).keys()):
        prod = store["products"][pid]
        name = str(prod.get("name", pid))
        qty = int(float(prod.get("available_qty", 0)))
        reorder = int(float(prod.get("reorder_level", 0)))
        price = float(prod.get("selling_price", 0.0))
        exp_dt = _parse_expiry(prod.get("expiry_date", ""))

        if qty <= reorder:
            low_stock.append((pid, name, qty, reorder))

        if exp_dt is not None and exp_dt < today:
            expired.append((pid, name, exp_dt.isoformat(), qty))
        else:
            saleable_units += qty
            saleable_value += qty * price
            if exp_dt is not None:
                days_left = (exp_dt - today).days
                if 0 <= days_left <= near_expiry_days:
                    near_expiry.append((pid, name, exp_dt.isoformat(), days_left))

    return {
        "low_stock": low_stock,
        "near_expiry": near_expiry,
        "expired": expired,
        "saleable_units": saleable_units,
        "saleable_value": round(saleable_value, 2),
    }


# ---------------------------------------------------------------------------
# D4: Product-Wise Stock & Sales Report
# ---------------------------------------------------------------------------

def generate_product_stock_sales_report(store):
    """Generates a product-wise inventory status and sales performance table."""
    products = store.get("products", {})
    if not products:
        return "No products available in the store."

    today = date.today()
    units_sold = {}
    item_revenue = {}

    for bill in _valid_sales(store):
        for item in bill.get("items", []):
            pid = item.get("product_id", "")
            qty = int(float(item.get("qty", 0)))
            price = float(item.get("unit_price", 0.0))
            units_sold[pid] = units_sold.get(pid, 0) + qty
            item_revenue[pid] = item_revenue.get(pid, 0.0) + (qty * price)

    lines = [
        "=" * 94,
        "                 GREENBASKET - PRODUCT-WISE STOCK & SALES REPORT",
        f"                          Generated On: {today.isoformat()}",
        "=" * 94,
        f"{'ID':<6} {'Product Name':<20} {'Category':<14} {'Stock':>6} "
        f"{'Reorder':>7} {'Status':<12} {'Sold':>6} {'Sales Val':>12}",
        "-" * 94,
    ]

    total_saleable_units = 0
    total_units_sold = 0
    total_item_sales = 0.0

    for pid in sorted(products.keys()):
        prod = products[pid]
        name = str(prod.get("name", ""))[:20]
        cat = str(prod.get("category", ""))[:14]
        stock = int(float(prod.get("available_qty", 0)))
        reorder = int(float(prod.get("reorder_level", 0)))
        exp_dt = _parse_expiry(prod.get("expiry_date", ""))

        if exp_dt is not None and exp_dt < today:
            status = "EXPIRED"
        elif stock <= 0:
            status = "OUT OF STOCK"
        elif stock <= reorder:
            status = "LOW STOCK"
            total_saleable_units += stock
        else:
            status = "SALEABLE"
            total_saleable_units += stock

        sold = units_sold.get(pid, 0)
        rev = round(item_revenue.get(pid, 0.0), 2)
        total_units_sold += sold
        total_item_sales += rev

        lines.append(
            f"{pid:<6} {name:<20} {cat:<14} {stock:>6} "
            f"{reorder:>7} {status:<12} {sold:>6} {rev:>12.2f}"
        )

    lines.extend([
        "-" * 94,
        f"Total Products: {len(products)} | Saleable Stock Units: {total_saleable_units} "
        f"| Total Units Sold: {total_units_sold} | Item Sales Value: Rs. {total_item_sales:,.2f}",
        "Note: Expired products are excluded from saleable stock. Cancelled bills are excluded.",
        "=" * 94,
    ])
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# D5 (Part 1): Supplier-Wise Purchase Report
# ---------------------------------------------------------------------------

def generate_supplier_purchase_report(store, supplier_id=None):
    """Generates supplier-wise purchase orders, units supplied, and expenditure."""
    suppliers = store.get("suppliers", {})
    purchases = store.get("purchases", [])
    products = store.get("products", {})

    filter_key = None
    if supplier_id and str(supplier_id).strip():
        filter_key = _find_key(suppliers, supplier_id)
        if filter_key is None:
            return f"Supplier '{supplier_id}' was not found."

    grouped = {}
    for p in purchases:
        sid = p.get("supplier_id", "")
        if filter_key is None or sid == filter_key:
            grouped.setdefault(sid, []).append(p)

    target_ids = [filter_key] if filter_key else sorted(
        set(list(suppliers.keys()) + list(grouped.keys()))
    )
    if not target_ids:
        return "No supplier or purchase records found."

    lines = [
        "=" * 84,
        "                   GREENBASKET - SUPPLIER-WISE PURCHASE REPORT",
        f"                        Generated On: {date.today().isoformat()}",
        "=" * 84,
    ]

    grand_orders = 0
    grand_units = 0
    grand_spend = 0.0

    for sid in target_ids:
        sup = suppliers.get(sid, {})
        sup_name = sup.get("name", "Unknown Supplier")
        contact = sup.get("contact", "-")
        records = grouped.get(sid, [])

        lines.append(f"\nSupplier: {sup_name} ({sid}) | Contact: {contact}")
        lines.append("-" * 84)

        if not records:
            lines.append("  No purchase transactions recorded.")
            continue

        lines.append(
            f"{'Pur.ID':<8} {'Date':<12} {'Prod.ID':<8} {'Product Name':<22} "
            f"{'Qty':>6} {'Unit Cost':>10} {'Total':>12}"
        )
        lines.append("-" * 84)

        sup_units = 0
        sup_spend = 0.0
        for rec in records:
            pid = rec.get("product_id", "")
            p_name = str(products.get(pid, {}).get("name", "Unknown"))[:22]
            qty = int(float(rec.get("qty_purchased", 0)))
            cost = float(rec.get("unit_cost", 0.0))
            line_total = round(qty * cost, 2)
            sup_units += qty
            sup_spend = round(sup_spend + line_total, 2)
            lines.append(
                f"{rec.get('purchase_id', ''):<8} {rec.get('purchase_date', ''):<12} "
                f"{pid:<8} {p_name:<22} {qty:>6} {cost:>10.2f} {line_total:>12.2f}"
            )

        grand_orders += len(records)
        grand_units += sup_units
        grand_spend = round(grand_spend + sup_spend, 2)
        lines.append("-" * 84)
        lines.append(
            f"Subtotal -> Orders: {len(records)} | Units Purchased: {sup_units} "
            f"| Expenditure: Rs. {sup_spend:,.2f}"
        )

    lines.extend([
        "\n" + "=" * 84,
        f"GRAND TOTAL -> Orders: {grand_orders} | Units: {grand_units} "
        f"| Total Purchase Expenditure: Rs. {grand_spend:,.2f}",
        "=" * 84,
    ])
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# D5 (Part 2): Customer-Wise Billing Report
# ---------------------------------------------------------------------------

def generate_customer_billing_report(store, customer_id=None):
    """Generates customer-wise billing history and spend totals."""
    customers = store.get("customers", {})
    sales = store.get("sales", [])

    filter_key = None
    if customer_id and str(customer_id).strip():
        filter_key = _find_key(customers, customer_id)
        if filter_key is None:
            return f"Customer '{customer_id}' was not found."

    grouped = {}
    for bill in sales:
        cid = bill.get("customer_id", "")
        if filter_key is None or cid == filter_key:
            grouped.setdefault(cid, []).append(bill)

    target_ids = [filter_key] if filter_key else sorted(
        set(list(customers.keys()) + list(grouped.keys()))
    )
    if not target_ids:
        return "No customer or billing records found."

    lines = [
        "=" * 84,
        "                   GREENBASKET - CUSTOMER-WISE BILLING REPORT",
        f"                        Generated On: {date.today().isoformat()}",
        "=" * 84,
    ]

    grand_valid_bills = 0
    grand_cancelled_bills = 0
    grand_revenue = 0.0

    for cid in target_ids:
        cust = customers.get(cid, {})
        c_name = cust.get("name", "Unknown Customer")
        tier = cust.get("membership_type", "Regular")
        contact = cust.get("contact", "-")
        bills = grouped.get(cid, [])

        lines.append(f"\nCustomer: {c_name} ({cid}) | Membership: {tier} | Contact: {contact}")
        lines.append("-" * 84)

        if not bills:
            lines.append("  No bills recorded.")
            continue

        lines.append(
            f"{'Bill ID':<10} {'Date':<12} {'Status':<11} {'Items':>6} "
            f"{'Subtotal':>10} {'Discount':>10} {'Tax':>9} {'Net Amt':>10}"
        )
        lines.append("-" * 84)

        c_valid = 0
        c_cancelled = 0
        c_spent = 0.0
        for bill in bills:
            item_count = sum(int(float(i.get("qty", 0))) for i in bill.get("items", []))
            net_amt = float(bill.get("final_amount", 0.0))
            if _is_cancelled(bill):
                c_cancelled += 1
            else:
                c_valid += 1
                c_spent = round(c_spent + net_amt, 2)

            lines.append(
                f"{bill.get('bill_id', ''):<10} {bill.get('sale_date', ''):<12} "
                f"{bill.get('status', ''):<11} {item_count:>6} "
                f"{float(bill.get('subtotal', 0.0)):>10.2f} "
                f"{float(bill.get('discount', 0.0)):>10.2f} "
                f"{float(bill.get('tax', 0.0)):>9.2f} "
                f"{net_amt:>10.2f}"
            )

        grand_valid_bills += c_valid
        grand_cancelled_bills += c_cancelled
        grand_revenue = round(grand_revenue + c_spent, 2)
        lines.append("-" * 84)
        lines.append(
            f"Summary -> Valid Bills: {c_valid} | Cancelled: {c_cancelled} "
            f"| Total Net Spent: Rs. {c_spent:,.2f}"
        )

    lines.extend([
        "\n" + "=" * 84,
        f"GRAND TOTAL -> Valid Bills: {grand_valid_bills} | Cancelled: {grand_cancelled_bills} "
        f"| Total Billed Revenue: Rs. {grand_revenue:,.2f}",
        "=" * 84,
    ])
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# D6: Overall Store Summary Report
# ---------------------------------------------------------------------------

def generate_overall_store_report(store, near_expiry_days=7):
    """
    Generates the overall store summary containing:
    products, low-stock items, near-expiry items, expired items, bills,
    sales revenue, purchase expenditure, and gross margin.
    """
    products = store.get("products", {})
    suppliers = store.get("suppliers", {})
    customers = store.get("customers", {})
    purchases = store.get("purchases", [])
    sales = store.get("sales", [])

    valid_bills = _valid_sales(store)
    cancelled_count = len(sales) - len(valid_bills)

    total_revenue = round(
        sum(float(b.get("final_amount", 0.0)) for b in valid_bills), 2
    )
    avg_bill = round(total_revenue / len(valid_bills), 2) if valid_bills else 0.0

    total_expenditure = round(
        sum(
            int(float(p.get("qty_purchased", 0))) * float(p.get("unit_cost", 0.0))
            for p in purchases
        ),
        2,
    )
    gross_margin = round(total_revenue - total_expenditure, 2)

    alerts = _stock_and_expiry_breakdown(store, near_expiry_days=near_expiry_days)

    lines = [
        "=" * 74,
        "                  GREENBASKET - OVERALL STORE REPORT",
        f"                     Generated On: {date.today().isoformat()}",
        "=" * 74,
        "1. MASTER INVENTORY OVERVIEW",
        f"   Total Registered Products   : {len(products)}",
        f"   Total Suppliers             : {len(suppliers)}",
        f"   Total Registered Customers  : {len(customers)}",
        f"   Saleable Stock Units        : {alerts['saleable_units']} (unexpired only)",
        f"   Saleable Inventory Value    : Rs. {alerts['saleable_value']:,.2f}",
        "-" * 74,
        "2. SALES, PURCHASES & FINANCIAL SUMMARY",
        f"   Total Bills Recorded        : {len(sales)}",
        f"   Valid Bills Processed       : {len(valid_bills)}",
        f"   Cancelled Bills (Excluded)  : {cancelled_count}",
        f"   Average Valid Bill Value    : Rs. {avg_bill:,.2f}",
        f"   Total Sales Revenue         : Rs. {total_revenue:,.2f}",
        f"   Total Purchase Expenditure  : Rs. {total_expenditure:,.2f}",
        f"   Gross Margin (Sales - Cost) : Rs. {gross_margin:,.2f}",
        "-" * 74,
        f"3. INVENTORY ALERTS (Near-Expiry Window: {near_expiry_days} days)",
        f"   Low-Stock Items             : {len(alerts['low_stock'])}",
    ]

    for pid, name, qty, reorder in alerts["low_stock"]:
        lines.append(f"     - {pid} | {name} (Stock: {qty}, Reorder Level: {reorder})")

    lines.append(f"   Near-Expiry Items           : {len(alerts['near_expiry'])}")
    for pid, name, exp_str, days_left in alerts["near_expiry"]:
        lines.append(f"     - {pid} | {name} (Expires: {exp_str}, {days_left} day(s) left)")

    lines.append(f"   Expired Items (Blocked)     : {len(alerts['expired'])}")
    for pid, name, exp_str, qty in alerts["expired"]:
        lines.append(f"     - {pid} | {name} (Expired: {exp_str}, Qty on shelf: {qty})")

    lines.append("=" * 74)
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Report File Export & Interactive Menu
# ---------------------------------------------------------------------------

def export_report_to_file(report_text, base_name, data_dir="data"):
    """Exports a generated report string into data/reports/<base_name>_YYYY-MM-DD.txt."""
    reports_dir = os.path.join(data_dir, "reports")
    os.makedirs(reports_dir, exist_ok=True)
    filename = f"{base_name}_{date.today().isoformat()}.txt"
    filepath = os.path.join(reports_dir, filename)
    with open(filepath, "w", encoding="utf-8") as fh:
        fh.write(report_text + "\n")
    return filepath


def _maybe_export(report_text, base_name, data_dir):
    save_ans = input("\nExport this report to a text file? (y/n): ").strip().lower()
    if save_ans == "y":
        path = export_report_to_file(report_text, base_name, data_dir=data_dir)
        print(f"[OK] Report saved to: {path}")


def menu_reports(store, data_dir="data", save_callback=None):
    """Interactive IDLE-friendly menu for Subpart D Reports & Data Management."""
    while True:
        print("\n" + "=" * 50)
        print("  MODULE D: REPORTS & DATA MANAGEMENT")
        print("=" * 50)
        print("  1. Product-Wise Stock & Sales Report")
        print("  2. Supplier-Wise Purchase Report")
        print("  3. Customer-Wise Billing Report")
        print("  4. Overall Store Summary Report")
        print("  5. Save All Records to CSV/JSON Now")
        print("  0. Back to Main Menu")
        print("-" * 50)

        choice = input("Select option (0-5): ").strip()

        if choice == "1":
            report = generate_product_stock_sales_report(store)
            print("\n" + report)
            _maybe_export(report, "product_stock_sales", data_dir)

        elif choice == "2":
            sid = input("Enter Supplier ID [Enter for ALL]: ").strip()
            report = generate_supplier_purchase_report(store, sid or None)
            print("\n" + report)
            _maybe_export(report, "supplier_purchases", data_dir)

        elif choice == "3":
            cid = input("Enter Customer ID [Enter for ALL]: ").strip()
            report = generate_customer_billing_report(store, cid or None)
            print("\n" + report)
            _maybe_export(report, "customer_billing", data_dir)

        elif choice == "4":
            raw_days = input("Near-expiry alert window in days [Enter for 7]: ").strip()
            days = 7
            if raw_days:
                try:
                    parsed = int(raw_days)
                    if parsed < 0:
                        raise ValueError
                    days = parsed
                except ValueError:
                    print("[Warning] Invalid number; defaulting to 7 days.")
            report = generate_overall_store_report(store, near_expiry_days=days)
            print("\n" + report)
            _maybe_export(report, "overall_store_report", data_dir)

        elif choice == "5":
            if save_callback:
                save_callback(store)
                print("[OK] All CSV and JSON records saved successfully.")
            else:
                print("[Info] Save callback not connected.")

        elif choice == "0":
            break

        else:
            print("[Invalid] Please enter a number between 0 and 5.")


run_module_d = menu_reports