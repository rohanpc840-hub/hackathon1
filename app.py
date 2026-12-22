"""
GreenBasket - Streamlit Web Interface (Localhost)
File: app.py

Run with:
    streamlit run app.py
"""

from datetime import date
import streamlit as st

import module_a_master as mod_a
import module_b_transactions as mod_b
import module_c_analytics as mod_c
import module_d_reports as mod_d
from module_d_storage import DEFAULT_DATA_DIR, load_all_data, save_all_data


MEMBERSHIP_OPTIONS = ("Gold", "Silver", "Regular")
RETURN_CONDITIONS = getattr(
    mod_b, "VALID_RETURN_CONDITIONS", ("Resaleable", "Damaged", "Expired")
)


# ---------------------------------------------------------------------------
# Session State & Persistence Helpers
# ---------------------------------------------------------------------------

def init_state():
    if "store" not in st.session_state:
        st.session_state["store"] = load_all_data(DEFAULT_DATA_DIR)
    if "cart" not in st.session_state:
        st.session_state["cart"] = []
    if "last_bill_id" not in st.session_state:
        st.session_state["last_bill_id"] = None


def persist():
    save_all_data(st.session_state["store"], DEFAULT_DATA_DIR)


def reload_from_disk():
    st.session_state["store"] = load_all_data(DEFAULT_DATA_DIR)
    st.session_state["cart"] = []


# ---------------------------------------------------------------------------
# Page 1: Dashboard Overview
# ---------------------------------------------------------------------------

def render_dashboard(store):
    st.title("GreenBasket Store Dashboard")

    fin = mod_c.financial_summary(store)
    metrics = mod_c.bill_metrics(store)
    alerts = mod_c.stock_and_expiry_alerts(store, days=7)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Sales Revenue", f"Rs. {fin['total_sales_revenue']:,.2f}")
    c2.metric("Purchase Expenditure", f"Rs. {fin['total_purchase_expenditure']:,.2f}")
    c3.metric("Gross Margin", f"Rs. {fin['gross_margin']:,.2f}")
    c4.metric(
        "Valid Bills",
        metrics["valid_bills_processed"],
        f"Avg Rs. {metrics['average_bill_value']:,.2f}",
    )

    st.divider()

    a1, a2, a3, a4 = st.columns(4)
    a1.metric("Total Products", len(store["products"]))
    a2.metric("Low Stock Alerts", alerts["low_stock_count"])
    a3.metric("Near Expiry (7d)", alerts["near_expiry_count"])
    a4.metric("Expired Products", alerts["expired_count"])

    left, right = st.columns(2)
    with left:
        st.subheader("Top Selling Products")
        if store["products"]:
            top_data = mod_c.top_and_least_selling_products(store, n=5)["top_selling"]
            st.dataframe(top_data, use_container_width=True, hide_index=True)
        else:
            st.info("No products added yet.")

    with right:
        st.subheader("Daily Sales Trend")
        trends = mod_c.sales_trends(store, period="daily")
        if trends:
            st.line_chart(trends, x="period", y="revenue")
        else:
            st.info("No valid sales recorded yet.")

    if alerts["low_stock_products"] or alerts["near_expiry_products"] or alerts["expired_products"]:
        st.divider()
        st.subheader("Action Required")
        t1, t2, t3 = st.tabs(["Low Stock", "Near Expiry (7 days)", "Expired"])
        with t1:
            if alerts["low_stock_products"]:
                st.dataframe(alerts["low_stock_products"], use_container_width=True, hide_index=True)
            else:
                st.success("All products are above reorder levels.")
        with t2:
            if alerts["near_expiry_products"]:
                st.dataframe(alerts["near_expiry_products"], use_container_width=True, hide_index=True)
            else:
                st.success("No products expiring in the next 7 days.")
        with t3:
            if alerts["expired_products"]:
                st.dataframe(alerts["expired_products"], use_container_width=True, hide_index=True)
            else:
                st.success("No expired products in inventory.")


# ---------------------------------------------------------------------------
# Page 2: Master Data Management (Part A)
# ---------------------------------------------------------------------------

def render_master_data(store):
    st.title("Master Data Management (Part A)")
    tab_prod, tab_sup, tab_cust, tab_alerts = st.tabs(
        ["Products", "Suppliers", "Customers", "Stock & Expiry Alerts"]
    )

    # --- Products Tab ---
    with tab_prod:
        col_search, col_field = st.columns([3, 1])
        query = col_search.text_input("Search products", key="prod_search_q")
        field = col_field.selectbox(
            "Field",
            ["all", "product_id", "name", "category", "supplier_id"],
            key="prod_search_f",
        )

        products = (
            mod_a.search_products(store, query, field)
            if query.strip()
            else mod_a.display_products(store)
        )
        if products:
            st.dataframe(products, use_container_width=True, hide_index=True)
        else:
            st.info("No products found.")

        st.divider()
        c_add, c_edit = st.columns(2)

        with c_add:
            st.subheader("Add Product")
            with st.form("add_product_form", clear_on_submit=True):
                pid = st.text_input("Product ID (e.g., P001)")
                name = st.text_input("Product Name")
                category = st.text_input("Category (e.g., Grains, Dairy, Fruits)")
                unit = st.text_input("Unit (e.g., kg, pack, bottle)")
                price = st.number_input("Selling Price (Rs.)", min_value=0.01, value=10.0, step=1.0)
                qty = st.number_input("Available Quantity", min_value=0, value=0, step=1)
                reorder = st.number_input("Reorder Level", min_value=0, value=5, step=1)
                has_expiry = st.checkbox("Perishable (has expiry date)")
                expiry_val = st.date_input("Expiry Date", value=date.today()) if has_expiry else None
                sup_options = [""] + sorted(store["suppliers"].keys())
                sup_id = st.selectbox("Supplier ID (optional)", sup_options)

                if st.form_submit_button("Add Product", type="primary"):
                    payload = {
                        "product_id": pid.strip(),
                        "name": name.strip(),
                        "category": category.strip(),
                        "unit": unit.strip(),
                        "selling_price": price,
                        "available_qty": int(qty),
                        "reorder_level": int(reorder),
                        "expiry_date": expiry_val.isoformat() if expiry_val else "",
                        "supplier_id": sup_id,
                    }
                    if mod_a.add_product(store, payload):
                        persist()
                        st.success(f"Product '{pid.strip()}' added.")
                        st.rerun()
                    else:
                        st.error("Failed to add product. Check unique ID, name, category, and valid supplier.")

        with c_edit:
            st.subheader("Update / Delete Product")
            prod_ids = sorted(store["products"].keys())
            if not prod_ids:
                st.info("Add a product first to update or delete.")
            else:
                sel_pid = st.selectbox("Select Product", prod_ids, key="edit_prod_sel")
                cur = store["products"][sel_pid]

                with st.form("update_product_form"):
                    u_name = st.text_input("Name", value=cur.get("name", ""))
                    u_cat = st.text_input("Category", value=cur.get("category", ""))
                    u_unit = st.text_input("Unit", value=cur.get("unit", ""))
                    u_price = st.number_input(
                        "Selling Price (Rs.)",
                        min_value=0.01,
                        value=max(0.01, float(cur.get("selling_price", 1.0))),
                        step=1.0,
                    )
                    u_qty = st.number_input(
                        "Available Quantity",
                        min_value=0,
                        value=max(0, int(cur.get("available_qty", 0))),
                        step=1,
                    )
                    u_reorder = st.number_input(
                        "Reorder Level",
                        min_value=0,
                        value=max(0, int(cur.get("reorder_level", 0))),
                        step=1,
                    )
                    u_expiry = st.text_input(
                        "Expiry Date (YYYY-MM-DD or blank)",
                        value=str(cur.get("expiry_date", "")),
                    )
                    sup_options = [""] + sorted(store["suppliers"].keys())
                    cur_sup = cur.get("supplier_id", "")
                    sup_idx = sup_options.index(cur_sup) if cur_sup in sup_options else 0
                    u_sup = st.selectbox("Supplier ID", sup_options, index=sup_idx)

                    if st.form_submit_button("Update Product"):
                        updates = {
                            "name": u_name.strip(),
                            "category": u_cat.strip(),
                            "unit": u_unit.strip(),
                            "selling_price": u_price,
                            "available_qty": int(u_qty),
                            "reorder_level": int(u_reorder),
                            "expiry_date": u_expiry.strip(),
                            "supplier_id": u_sup,
                        }
                        if mod_a.update_product(store, sel_pid, updates):
                            persist()
                            st.success(f"Product '{sel_pid}' updated.")
                            st.rerun()
                        else:
                            st.error("Update failed. Verify date format (YYYY-MM-DD) and numeric fields.")

                if st.button(f"Delete Product '{sel_pid}'", type="secondary"):
                    if mod_a.delete_product(store, sel_pid):
                        persist()
                        st.success(f"Product '{sel_pid}' deleted.")
                        st.rerun()
                    else:
                        st.error("Cannot delete: product is referenced in purchases or sales history.")

    # --- Suppliers Tab ---
    with tab_sup:
        s_query = st.text_input("Search suppliers (ID or Name)", key="sup_search_q")
        suppliers = (
            mod_a.search_suppliers(store, s_query)
            if s_query.strip()
            else mod_a.display_suppliers(store)
        )
        if suppliers:
            st.dataframe(suppliers, use_container_width=True, hide_index=True)
        else:
            st.info("No suppliers found.")

        st.divider()
        c_add, c_edit = st.columns(2)

        with c_add:
            st.subheader("Add Supplier")
            with st.form("add_supplier_form", clear_on_submit=True):
                sid = st.text_input("Supplier ID (e.g., S001)")
                s_name = st.text_input("Supplier Name")
                s_contact = st.text_input("Contact Number")
                s_address = st.text_input("Address")
                s_cats = st.text_input("Supplied Categories (e.g., Grains, Dairy)")
                if st.form_submit_button("Add Supplier", type="primary"):
                    payload = {
                        "supplier_id": sid.strip(),
                        "name": s_name.strip(),
                        "contact": s_contact.strip(),
                        "address": s_address.strip(),
                        "supplied_categories": s_cats.strip(),
                    }
                    if mod_a.add_supplier(store, payload):
                        persist()
                        st.success(f"Supplier '{sid.strip()}' added.")
                        st.rerun()
                    else:
                        st.error("Invalid supplier details or duplicate Supplier ID.")

        with c_edit:
            st.subheader("Update / Delete Supplier")
            sup_ids = sorted(store["suppliers"].keys())
            if not sup_ids:
                st.info("No suppliers available.")
            else:
                sel_sid = st.selectbox("Select Supplier", sup_ids, key="edit_sup_sel")
                cur = store["suppliers"][sel_sid]
                with st.form("update_supplier_form"):
                    u_name = st.text_input("Name", value=cur.get("name", ""))
                    u_contact = st.text_input("Contact", value=cur.get("contact", ""))
                    u_addr = st.text_input("Address", value=cur.get("address", ""))
                    u_cats = st.text_input(
                        "Supplied Categories", value=cur.get("supplied_categories", "")
                    )
                    if st.form_submit_button("Update Supplier"):
                        updates = {
                            "name": u_name.strip(),
                            "contact": u_contact.strip(),
                            "address": u_addr.strip(),
                            "supplied_categories": u_cats.strip(),
                        }
                        if mod_a.update_supplier(store, sel_sid, updates):
                            persist()
                            st.success(f"Supplier '{sel_sid}' updated.")
                            st.rerun()
                        else:
                            st.error("Update failed.")

                if st.button(f"Delete Supplier '{sel_sid}'"):
                    if mod_a.delete_supplier(store, sel_sid):
                        persist()
                        st.success(f"Supplier '{sel_sid}' deleted.")
                        st.rerun()
                    else:
                        st.error("Cannot delete: supplier is linked to existing products or purchases.")

    # --- Customers Tab ---
    with tab_cust:
        c_query = st.text_input("Search customers (ID or Name)", key="cust_search_q")
        customers = (
            mod_a.search_customers(store, c_query)
            if c_query.strip()
            else mod_a.display_customers(store)
        )
        if customers:
            st.dataframe(customers, use_container_width=True, hide_index=True)
        else:
            st.info("No customers found.")

        st.divider()
        c_add, c_edit = st.columns(2)

        with c_add:
            st.subheader("Add Customer")
            with st.form("add_customer_form", clear_on_submit=True):
                cid = st.text_input("Customer ID (e.g., C001)")
                c_name = st.text_input("Customer Name")
                c_contact = st.text_input("Contact Number")
                c_tier = st.selectbox("Membership Type", MEMBERSHIP_OPTIONS, index=2)
                if st.form_submit_button("Add Customer", type="primary"):
                    payload = {
                        "customer_id": cid.strip(),
                        "name": c_name.strip(),
                        "contact": c_contact.strip(),
                        "membership_type": c_tier,
                    }
                    if mod_a.add_customer(store, payload):
                        persist()
                        st.success(f"Customer '{cid.strip()}' added.")
                        st.rerun()
                    else:
                        st.error("Invalid customer details or duplicate Customer ID.")

        with c_edit:
            st.subheader("Update / Delete Customer")
            cust_ids = sorted(store["customers"].keys())
            if not cust_ids:
                st.info("No customers available.")
            else:
                sel_cid = st.selectbox("Select Customer", cust_ids, key="edit_cust_sel")
                cur = store["customers"][sel_cid]
                with st.form("update_customer_form"):
                    u_name = st.text_input("Name", value=cur.get("name", ""))
                    u_contact = st.text_input("Contact", value=cur.get("contact", ""))
                    cur_tier = cur.get("membership_type", "Regular")
                    t_idx = (
                        MEMBERSHIP_OPTIONS.index(cur_tier)
                        if cur_tier in MEMBERSHIP_OPTIONS
                        else 2
                    )
                    u_tier = st.selectbox("Membership Type", MEMBERSHIP_OPTIONS, index=t_idx)
                    if st.form_submit_button("Update Customer"):
                        updates = {
                            "name": u_name.strip(),
                            "contact": u_contact.strip(),
                            "membership_type": u_tier,
                        }
                        if mod_a.update_customer(store, sel_cid, updates):
                            persist()
                            st.success(f"Customer '{sel_cid}' updated.")
                            st.rerun()
                        else:
                            st.error("Update failed.")

                if st.button(f"Delete Customer '{sel_cid}'"):
                    if mod_a.delete_customer(store, sel_cid):
                        persist()
                        st.success(f"Customer '{sel_cid}' deleted.")
                        st.rerun()
                    else:
                        st.error("Cannot delete: customer has existing sales bills.")

    # --- Stock & Expiry Alerts Tab ---
    with tab_alerts:
        days = st.slider("Near-expiry alert window (days)", min_value=0, max_value=60, value=7)
        low_list = mod_a.get_low_stock_products(store)
        exp_list = mod_a.get_near_expiry_products(store, days=days)

        st.subheader(f"Low Stock Products ({len(low_list)})")
        if low_list:
            st.dataframe(low_list, use_container_width=True, hide_index=True)
        else:
            st.success("No low-stock products.")

        st.subheader(f"Near-Expiry & Expired Products ({len(exp_list)})")
        if exp_list:
            st.dataframe(exp_list, use_container_width=True, hide_index=True)
        else:
            st.success("No products expiring soon or expired.")


# ---------------------------------------------------------------------------
# Page 3: Purchases, Sales & Billing (Part B)
# ---------------------------------------------------------------------------

def render_transactions(store):
    st.title("Purchases, Sales & Billing (Part B)")
    tab_bill, tab_pur, tab_ret, tab_hist = st.tabs(
        ["Create Sales Bill", "Record Purchase", "Returns & Cancellations", "Receipts & Summaries"]
    )

    # --- Tab 1: Create Sales Bill ---
    with tab_bill:
        if not store["customers"] or not store["products"]:
            st.warning("Add at least one customer and one product in Master Data first.")
        else:
            cust_ids = sorted(store["customers"].keys())
            sel_cust = st.selectbox(
                "Customer",
                cust_ids,
                format_func=lambda cid: (
                    f"{cid} - {store['customers'][cid]['name']} "
                    f"({store['customers'][cid].get('membership_type', 'Regular')})"
                ),
            )

            st.subheader("Add Items to Cart")
            prod_ids = sorted(store["products"].keys())
            col_p, col_q, col_btn = st.columns([3, 1, 1])
            sel_prod = col_p.selectbox(
                "Product",
                prod_ids,
                format_func=lambda pid: (
                    f"{pid} - {store['products'][pid]['name']} | "
                    f"Rs. {store['products'][pid]['selling_price']:.2f} | "
                    f"Stock: {store['products'][pid]['available_qty']}"
                ),
            )
            add_qty = col_q.number_input("Qty", min_value=1, value=1, step=1, key="cart_qty")
            col_btn.write("")
            col_btn.write("")
            if col_btn.button("Add to Cart"):
                st.session_state["cart"].append({"product_id": sel_prod, "qty": int(add_qty)})
                st.rerun()

            if st.session_state["cart"]:
                cart_rows = []
                for idx, entry in enumerate(st.session_state["cart"]):
                    p = store["products"].get(entry["product_id"], {})
                    rate = float(p.get("selling_price", 0.0))
                    cart_rows.append({
                        "#": idx + 1,
                        "Product ID": entry["product_id"],
                        "Name": p.get("name", "Unknown"),
                        "Qty": entry["qty"],
                        "Rate (Rs.)": rate,
                        "Line Total (Rs.)": round(rate * entry["qty"], 2),
                    })
                st.dataframe(cart_rows, use_container_width=True, hide_index=True)

                c_date, c_id = st.columns(2)
                sale_date = c_date.date_input("Sale Date", value=date.today(), key="sale_dt")
                custom_bill_id = c_id.text_input("Bill ID (leave blank to auto-generate)")

                b1, b2 = st.columns(2)
                if b1.button("Finalize & Create Bill", type="primary"):
                    try:
                        bill = mod_b.create_sale_bill(
                            store,
                            customer_id=sel_cust,
                            cart_items=st.session_state["cart"],
                            sale_date=sale_date.isoformat(),
                            bill_id=custom_bill_id.strip() or None,
                        )
                        persist()
                        st.session_state["cart"] = []
                        st.session_state["last_bill_id"] = bill["bill_id"]
                        st.success(
                            f"Bill {bill['bill_id']} created! "
                            f"Final Amount: Rs. {bill['final_amount']:,.2f}"
                        )
                        st.rerun()
                    except mod_b.TransactionError as exc:
                        st.error(str(exc))

                if b2.button("Clear Cart"):
                    st.session_state["cart"] = []
                    st.rerun()
            else:
                st.info("Cart is empty. Select a product and click 'Add to Cart'.")

            if st.session_state.get("last_bill_id"):
                try:
                    receipt = mod_b.format_customer_bill(store, st.session_state["last_bill_id"])
                    st.subheader(f"Latest Receipt ({st.session_state['last_bill_id']})")
                    st.code(receipt, language="text")
                except mod_b.TransactionError:
                    pass

    # --- Tab 2: Record Supplier Purchase ---
    with tab_pur:
        if not store["suppliers"] or not store["products"]:
            st.warning("Add at least one supplier and one product in Master Data first.")
        else:
            with st.form("record_purchase_form", clear_on_submit=True):
                sup_id = st.selectbox(
                    "Supplier",
                    sorted(store["suppliers"].keys()),
                    format_func=lambda sid: f"{sid} - {store['suppliers'][sid]['name']}",
                )
                prod_id = st.selectbox(
                    "Product",
                    sorted(store["products"].keys()),
                    format_func=lambda pid: (
                        f"{pid} - {store['products'][pid]['name']} "
                        f"(Current Stock: {store['products'][pid]['available_qty']})"
                    ),
                )
                c1, c2 = st.columns(2)
                qty = c1.number_input("Quantity Purchased", min_value=1, value=10, step=1)
                cost = c2.number_input("Unit Cost (Rs.)", min_value=0.01, value=50.0, step=1.0)
                c3, c4 = st.columns(2)
                p_date = c3.date_input("Purchase Date", value=date.today())
                p_id = c4.text_input("Purchase ID (leave blank to auto-generate)")

                if st.form_submit_button("Record Purchase & Restock", type="primary"):
                    try:
                        pur = mod_b.record_purchase(
                            store,
                            supplier_id=sup_id,
                            product_id=prod_id,
                            qty_purchased=int(qty),
                            unit_cost=float(cost),
                            purchase_date=p_date.isoformat(),
                            purchase_id=p_id.strip() or None,
                        )
                        persist()
                        new_qty = store["products"][pur["product_id"]]["available_qty"]
                        st.success(
                            f"Purchase {pur['purchase_id']} recorded. "
                            f"New stock for {pur['product_id']}: {new_qty}"
                        )
                    except mod_b.TransactionError as exc:
                        st.error(str(exc))

    # --- Tab 3: Returns & Cancellations ---
    with tab_ret:
        active_bills = [
            b for b in store["sales"] if str(b.get("status", "")).casefold() != "cancelled"
        ]
        if not active_bills:
            st.info("No active (non-cancelled) bills available for return or cancellation.")
        else:
            col_item, col_cancel = st.columns(2)

            with col_item:
                st.subheader("Return Specific Item")
                sel_bill_id = st.selectbox(
                    "Select Bill",
                    [b["bill_id"] for b in active_bills],
                    key="ret_bill_sel",
                )
                bill_obj = next(b for b in active_bills if b["bill_id"] == sel_bill_id)
                active_items = bill_obj.get("items", [])

                if not active_items:
                    st.info("No active items left on this bill.")
                else:
                    sel_item_pid = st.selectbox(
                        "Product to Return",
                        [it["product_id"] for it in active_items],
                        format_func=lambda pid: (
                            f"{pid} - {store['products'].get(pid, {}).get('name', pid)} "
                            f"(Active Qty: {next(i['qty'] for i in active_items if i['product_id'] == pid)})"
                        ),
                    )
                    max_ret = int(
                        next(i["qty"] for i in active_items if i["product_id"] == sel_item_pid)
                    )
                    ret_qty = st.number_input(
                        "Quantity to Return", min_value=1, max_value=max_ret, value=1, step=1
                    )
                    ret_cond = st.selectbox("Return Condition", RETURN_CONDITIONS, key="ret_cond")

                    if st.button("Process Item Return", type="primary"):
                        try:
                            res = mod_b.return_sale_item(
                                store, sel_bill_id, sel_item_pid, int(ret_qty), ret_cond
                            )
                            persist()
                            st.success(
                                f"Returned {res['qty_returned']} x {res['product_id']} | "
                                f"Refund: Rs. {res['refund_amount']:,.2f} | {res['note']}"
                            )
                            st.rerun()
                        except mod_b.TransactionError as exc:
                            st.error(str(exc))

            with col_cancel:
                st.subheader("Cancel Entire Bill")
                cancel_bill_id = st.selectbox(
                    "Bill to Cancel",
                    [b["bill_id"] for b in active_bills],
                    key="cancel_bill_sel",
                )
                cancel_cond = st.selectbox(
                    "Condition of Cancelled Items", RETURN_CONDITIONS, key="cancel_cond"
                )
                if st.button("Cancel Bill", type="secondary"):
                    try:
                        res = mod_b.cancel_sale_bill(
                            store, cancel_bill_id, item_condition=cancel_cond
                        )
                        persist()
                        st.success(
                            f"Bill {res['bill_id']} cancelled. "
                            f"Refund: Rs. {res['refund_amount']:,.2f}"
                        )
                        if res["restocked"]:
                            st.write("Restocked:", ", ".join(res["restocked"]))
                        if res["not_restocked"]:
                            st.write("Not restocked:", ", ".join(res["not_restocked"]))
                        st.rerun()
                    except mod_b.TransactionError as exc:
                        st.error(str(exc))

    # --- Tab 4: Receipts & Purchase Summary ---
    with tab_hist:
        st.subheader("Customer Sales Receipt")
        if store["sales"]:
            bill_ids = [b["bill_id"] for b in store["sales"]]
            view_bill = st.selectbox("Select Bill ID", bill_ids, key="view_bill_sel")
            st.code(mod_b.format_customer_bill(store, view_bill), language="text")
        else:
            st.info("No sales bills recorded yet.")

        st.divider()
        st.subheader("Supplier Purchase Summary")
        sup_filter_opts = ["ALL"] + sorted(store["suppliers"].keys())
        sel_sup_filter = st.selectbox("Filter by Supplier", sup_filter_opts)
        summary_text = mod_b.format_supplier_purchase_summary(
            store, None if sel_sup_filter == "ALL" else sel_sup_filter
        )
        st.code(summary_text, language="text")


# ---------------------------------------------------------------------------
# Page 4: Sales & Inventory Analytics (Part C)
# ---------------------------------------------------------------------------

def render_analytics(store):
    st.title("Sales & Inventory Analytics (Part C)")

    fin = mod_c.financial_summary(store)
    b_met = mod_c.bill_metrics(store)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Sales Revenue", f"Rs. {fin['total_sales_revenue']:,.2f}")
    m2.metric("Purchase Expenditure", f"Rs. {fin['total_purchase_expenditure']:,.2f}")
    m3.metric("Gross Margin", f"Rs. {fin['gross_margin']:,.2f}")
    m4.metric(
        "Average Bill Value",
        f"Rs. {b_met['average_bill_value']:,.2f}",
        f"{b_met['valid_bills_processed']} valid bill(s)",
    )

    st.divider()

    # Top & Least Selling + Highest Revenue
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Top & Least Selling Products")
        n_val = st.number_input("Top / Least N", min_value=1, max_value=20, value=3, step=1)
        if store["products"]:
            ranked = mod_c.top_and_least_selling_products(store, n=int(n_val))
            st.markdown("**Top Selling**")
            st.dataframe(ranked["top_selling"], use_container_width=True, hide_index=True)
            st.markdown("**Least Selling**")
            st.dataframe(ranked["least_selling"], use_container_width=True, hide_index=True)
        else:
            st.info("No products available.")

    with col2:
        st.subheader("Highest Revenue Products")
        rev_prods = mod_c.highest_revenue_products(store)
        if rev_prods:
            st.dataframe(rev_prods, use_container_width=True, hide_index=True)
            st.bar_chart(rev_prods, x="name", y="revenue")
        else:
            st.info("No valid product sales yet.")

    st.divider()

    # Category Summary & Top Suppliers
    col3, col4 = st.columns(2)
    with col3:
        st.subheader("Category-Wise Sales & Inventory")
        cat_dict = mod_c.category_summary(store)
        if cat_dict:
            cat_rows = [{"category": k, **v} for k, v in sorted(cat_dict.items())]
            st.dataframe(cat_rows, use_container_width=True, hide_index=True)
            st.bar_chart(cat_rows, x="category", y="sales_revenue")
        else:
            st.info("No category data available.")

    with col4:
        st.subheader("Top Suppliers by Purchase Value")
        sup_rank = mod_c.top_suppliers_by_purchase(store)
        if sup_rank:
            st.dataframe(sup_rank, use_container_width=True, hide_index=True)
            st.bar_chart(sup_rank, x="name", y="total_purchase_expenditure")
        else:
            st.info("No purchase transactions recorded.")

    st.divider()

    # Sales Trends
    st.subheader("Sales Trends")
    period = st.radio("Select Period", ["daily", "weekly", "monthly"], horizontal=True)
    trend_data = mod_c.sales_trends(store, period=period)
    if trend_data:
        st.line_chart(trend_data, x="period", y="revenue")
        st.dataframe(trend_data, use_container_width=True, hide_index=True)
    else:
        st.info("No valid sales to plot.")

    st.divider()

    # Stock & Expiry Alerts
    st.subheader("Stock & Expiry Alerts")
    alert_days = st.slider("Near-expiry days", min_value=0, max_value=60, value=7, key="c_days")
    alerts = mod_c.stock_and_expiry_alerts(store, days=alert_days)
    ac1, ac2, ac3 = st.columns(3)
    ac1.metric("Low Stock", alerts["low_stock_count"])
    ac2.metric(f"Near Expiry ({alert_days}d)", alerts["near_expiry_count"])
    ac3.metric("Expired", alerts["expired_count"])

    if alerts["low_stock_products"]:
        st.markdown("**Low Stock Items**")
        st.dataframe(alerts["low_stock_products"], use_container_width=True, hide_index=True)
    if alerts["near_expiry_products"]:
        st.markdown("**Near Expiry Items**")
        st.dataframe(alerts["near_expiry_products"], use_container_width=True, hide_index=True)
    if alerts["expired_products"]:
        st.markdown("**Expired Items**")
        st.dataframe(alerts["expired_products"], use_container_width=True, hide_index=True)


# ---------------------------------------------------------------------------
# Page 5: Reports & Data Management (Part D)
# ---------------------------------------------------------------------------

def render_reports(store):
    st.title("Reports & Data Management (Part D)")

    report_type = st.selectbox(
        "Choose Report",
        [
            "Overall Store Summary Report",
            "Product-Wise Stock & Sales Report",
            "Supplier-Wise Purchase Report",
            "Customer-Wise Billing Report",
        ],
    )

    report_text = ""
    base_name = "report"

    if report_type == "Overall Store Summary Report":
        days = st.number_input("Near-expiry window (days)", min_value=0, max_value=90, value=7)
        report_text = mod_d.generate_overall_store_report(store, near_expiry_days=int(days))
        base_name = "overall_store_report"

    elif report_type == "Product-Wise Stock & Sales Report":
        report_text = mod_d.generate_product_stock_sales_report(store)
        base_name = "product_stock_sales"

    elif report_type == "Supplier-Wise Purchase Report":
        opts = ["ALL"] + sorted(store["suppliers"].keys())
        sel = st.selectbox("Supplier Filter", opts)
        report_text = mod_d.generate_supplier_purchase_report(
            store, None if sel == "ALL" else sel
        )
        base_name = "supplier_purchases"

    elif report_type == "Customer-Wise Billing Report":
        opts = ["ALL"] + sorted(store["customers"].keys())
        sel = st.selectbox("Customer Filter", opts)
        report_text = mod_d.generate_customer_billing_report(
            store, None if sel == "ALL" else sel
        )
        base_name = "customer_billing"

    st.code(report_text, language="text")

    b1, b2 = st.columns(2)
    b1.download_button(
        label="Download Report (.txt)",
        data=report_text,
        file_name=f"{base_name}_{date.today().isoformat()}.txt",
        mime="text/plain",
        type="primary",
    )
    if b2.button("Save Report to data/reports/"):
        saved_path = mod_d.export_report_to_file(
            report_text, base_name, data_dir=DEFAULT_DATA_DIR
        )
        st.success(f"Saved to `{saved_path}`")


# ---------------------------------------------------------------------------
# Main App Layout
# ---------------------------------------------------------------------------

def run_app():
    st.set_page_config(page_title="GreenBasket Store System", layout="wide")
    init_state()
    store = st.session_state["store"]

    with st.sidebar:
        st.header("GreenBasket")
        st.caption("Grocery Inventory & Sales Analytics")
        page = st.radio(
            "Navigation",
            [
                "Dashboard",
                "Master Data (Part A)",
                "Purchases & Billing (Part B)",
                "Analytics (Part C)",
                "Reports & Export (Part D)",
            ],
        )

        st.divider()
        st.caption(
            f"Products: {len(store['products'])} | Suppliers: {len(store['suppliers'])} | "
            f"Customers: {len(store['customers'])}"
        )
        st.caption(f"Purchases: {len(store['purchases'])} | Bills: {len(store['sales'])}")

        c1, c2 = st.columns(2)
        if c1.button("Save"):
            persist()
            st.success("Saved!")
        if c2.button("Reload"):
            reload_from_disk()
            st.rerun()

    if page == "Dashboard":
        render_dashboard(store)
    elif page == "Master Data (Part A)":
        render_master_data(store)
    elif page == "Purchases & Billing (Part B)":
        render_transactions(store)
    elif page == "Analytics (Part C)":
        render_analytics(store)
    elif page == "Reports & Export (Part D)":
        render_reports(store)


if __name__ == "__main__":
    run_app()