import streamlit as st
from datetime import date

# Import all project modules directly
import module_a_master as mod_a
import module_b_transactions as mod_b
import module_c_analytics as mod_c
import module_d_reports as mod_d
from module_d_storage import DEFAULT_DATA_DIR, load_all_data, save_all_data
import validators

# ---------------------------------------------------------------------------
# Page Config & Minimal Obsidian / Deep Blue Theme
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="GreenBasket | Inventory & Sales",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
    /* Primary App Background - Soft Obsidian Black */
    .stApp {
        background-color: #090D16;
        color: #E2E8F0;
    }

    /* Sidebar - Deep Midnight Blue */
    section[data-testid="stSidebar"] {
        background-color: #0D1322;
        border-right: 1px solid #1E293B;
    }

    /* Headings */
    h1, h2, h3, h4 {
        color: #F8FAFC !important;
        font-weight: 600 !important;
        letter-spacing: -0.01em;
    }

    /* Metric Cards */
    div[data-testid="stMetric"] {
        background-color: #111827;
        border: 1px solid #1E293B;
        border-radius: 10px;
        padding: 16px 20px;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.35);
    }
    div[data-testid="stMetricLabel"] {
        color: #94A3B8 !important;
        font-size: 0.85rem !important;
    }
    div[data-testid="stMetricValue"] {
        color: #60A5FA !important;
        font-size: 1.65rem !important;
    }

    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: #0D1322;
        padding: 6px;
        border-radius: 10px;
        border: 1px solid #1E293B;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: transparent;
        color: #94A3B8;
        border-radius: 8px;
        padding: 8px 16px;
        font-weight: 500;
    }
    .stTabs [aria-selected="true"] {
        background-color: #1D4ED8 !important;
        color: #FFFFFF !important;
    }

    /* Primary & Secondary Buttons */
    .stButton > button {
        background-color: #1E3A8A;
        color: #F8FAFC;
        border: 1px solid #2563EB;
        border-radius: 8px;
        font-weight: 500;
        transition: all 0.15s ease-in-out;
    }
    .stButton > button:hover {
        background-color: #2563EB;
        border-color: #60A5FA;
        color: #FFFFFF;
    }

    /* Forms & Expanders */
    div[data-testid="stForm"], div[data-testid="stExpander"] {
        background-color: #0F172A;
        border: 1px solid #1E293B;
        border-radius: 10px;
        padding: 16px;
    }

    /* Dataframes & Tables */
    div[data-testid="stDataFrame"] {
        border: 1px solid #1E293B;
        border-radius: 8px;
    }

    /* Inputs */
    input, textarea, select {
        background-color: #0B1120 !important;
        color: #E2E8F0 !important;
        border-color: #1E293B !important;
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# State Initialization & Persistence Helpers
# ---------------------------------------------------------------------------
if "data_dir" not in st.session_state:
    st.session_state.data_dir = DEFAULT_DATA_DIR

if "store" not in st.session_state:
    st.session_state.store = load_all_data(st.session_state.data_dir)

if "pos_cart" not in st.session_state:
    st.session_state.pos_cart = []


def persist_store(notify=False):
    save_all_data(st.session_state.store, st.session_state.data_dir)
    if notify:
        st.toast("Saved all CSV and JSON records to disk.", icon="💾")


store = st.session_state.store

# ---------------------------------------------------------------------------
# Sidebar: Primary Navigation & Quick Storage Controls
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("## 🛒 GreenBasket")
    st.caption("Inventory, Billing & Analytics")
    st.divider()

    nav_section = st.radio(
        "Workspace",
        options=[
            "Overview & Analytics",
            "Point of Sale & Billing",
            "Purchases & Returns",
            "Master Catalog",
            "Reports & Data",
        ],
        label_visibility="collapsed",
    )

    st.divider()
    col_s1, col_s2 = st.columns(2)
    with col_s1:
        if st.button("💾 Save", use_container_width=True):
            persist_store(notify=True)
    with col_s2:
        if st.button("🔄 Reload", use_container_width=True):
            st.session_state.store = load_all_data(st.session_state.data_dir)
            st.rerun()

    st.markdown("<br>", unsafe_allow_html=True)
    alerts_preview = mod_c.stock_and_expiry_alerts(store, days=7)
    st.caption(
        f"Products: **{len(store['products'])}** · "
        f"Bills: **{len(store['sales'])}**\n\n"
        f"Low Stock: **{alerts_preview['low_stock_count']}** · "
        f"Expiring Soon: **{alerts_preview['near_expiry_count']}**"
    )


# ===========================================================================
# 1. OVERVIEW & ANALYTICS (Module C)
# ===========================================================================
if nav_section == "Overview & Analytics":
    st.title("Overview & Analytics")
    st.caption("Real-time store performance powered by Module C analytics")

    fin = mod_c.financial_summary(store)
    bills = mod_c.bill_metrics(store)
    alerts = mod_c.stock_and_expiry_alerts(store, days=7)

    # Top KPI Strip
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Sales Revenue", f"Rs. {fin['total_sales_revenue']:,.2f}")
    k2.metric("Gross Margin", f"Rs. {fin['gross_margin']:,.2f}")
    k3.metric("Valid Bills", f"{bills['valid_bills_processed']}")
    k4.metric("Avg Bill Value", f"Rs. {bills['average_bill_value']:,.2f}")

    st.markdown("<br>", unsafe_allow_html=True)

    tab_trends, tab_products, tab_categories, tab_alerts = st.tabs(
        ["Sales Trends", "Product & Supplier Rankings", "Category Breakdown", "Stock & Expiry Alerts"]
    )

    with tab_trends:
        col_t1, col_t2 = st.columns([1, 3])
        with col_t1:
            period = st.selectbox("Aggregation Period", ["daily", "weekly", "monthly"])
            st.metric("Purchase Expenditure", f"Rs. {fin['total_purchase_expenditure']:,.2f}")
        with col_t2:
            trends_data = mod_c.sales_trends(store, period=period)
            if trends_data:
                chart_map = {row["period"]: row["revenue"] for row in trends_data}
                st.bar_chart(chart_map, color="#3B82F6")
                st.dataframe(trends_data, use_container_width=True, hide_index=True)
            else:
                st.info("No valid sales records available to plot trends.")

    with tab_products:
        top_n = st.slider("Number of Top / Least Selling Items", min_value=1, max_value=10, value=3)
        ranked_qty = mod_c.top_and_least_selling_products(store, n=top_n)

        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Top Selling (By Units)")
            st.dataframe(ranked_qty["top_selling"], use_container_width=True, hide_index=True)
        with c2:
            st.subheader("Least Selling (By Units)")
            st.dataframe(ranked_qty["least_selling"], use_container_width=True, hide_index=True)

        c3, c4 = st.columns(2)
        with c3:
            st.subheader("Highest Revenue Products")
            st.dataframe(mod_c.highest_revenue_products(store), use_container_width=True, hide_index=True)
        with c4:
            st.subheader("Top Suppliers by Expenditure")
            st.dataframe(mod_c.top_suppliers_by_purchase(store), use_container_width=True, hide_index=True)

    with tab_categories:
        cat_data = mod_c.category_summary(store)
        if cat_data:
            rows = [{"category": k, **v} for k, v in cat_data.items()]
            st.dataframe(rows, use_container_width=True, hide_index=True)
        else:
            st.info("No category data available.")

    with tab_alerts:
        alert_days = st.number_input("Near-Expiry Window (Days)", min_value=0, max_value=90, value=7)
        live_alerts = mod_c.stock_and_expiry_alerts(store, days=int(alert_days))

        a1, a2, a3 = st.columns(3)
        a1.metric("Low Stock Items", live_alerts["low_stock_count"])
        a2.metric("Near Expiry Items", live_alerts["near_expiry_count"])
        a3.metric("Expired Items", live_alerts["expired_count"])

        col_a, col_b, col_c = st.columns(3)
        with col_a:
            st.subheader("Low Stock")
            st.dataframe(live_alerts["low_stock_products"], use_container_width=True, hide_index=True)
        with col_b:
            st.subheader("Near Expiry")
            st.dataframe(live_alerts["near_expiry_products"], use_container_width=True, hide_index=True)
        with col_c:
            st.subheader("Expired (Blocked)")
            st.dataframe(live_alerts["expired_products"], use_container_width=True, hide_index=True)


# ===========================================================================
# 2. POINT OF SALE & BILLING (Module B)
# ===========================================================================
elif nav_section == "Point of Sale & Billing":
    st.title("Point of Sale & Billing")
    st.caption("Create multi-item bills with automatic membership discounts, GST, and stock validation")

    tab_pos, tab_receipts = st.tabs(["New Sales Bill", "Receipts & Bill History"])

    with tab_pos:
        if not store["customers"] or not store["products"]:
            st.warning("Ensure at least one customer and one product exist in Master Catalog before billing.")
        else:
            col_left, col_right = st.columns([1.15, 1])

            with col_left:
                st.subheader("1. Select Customer & Build Cart")
                cust_options = {
                    f"{cid} — {c['name']} ({c.get('membership_type', 'Regular')})": cid
                    for cid, c in store["customers"].items()
                }
                selected_cust_label = st.selectbox("Customer", list(cust_options.keys()))
                selected_cust_id = cust_options[selected_cust_label]

                # Filter saleable products for quick selection
                prod_options = {}
                for pid, p in store["products"].items():
                    expired = validators.is_expired(p)
                    qty_avail = int(p.get("available_qty", 0))
                    status_tag = "EXPIRED" if expired else (f"{qty_avail} in stock" if qty_avail > 0 else "OUT OF STOCK")
                    prod_options[f"{pid} — {p['name']} | Rs. {p['selling_price']:.2f} ({status_tag})"] = pid

                with st.form("add_cart_form", clear_on_submit=True):
                    sel_prod_label = st.selectbox("Product", list(prod_options.keys()))
                    add_qty = st.number_input("Quantity", min_value=1, value=1, step=1)
                    if st.form_submit_button("Add to Cart", use_container_width=True):
                        pid = prod_options[sel_prod_label]
                        prod_obj = store["products"][pid]
                        if validators.is_expired(prod_obj):
                            st.error(f"Cannot add '{prod_obj['name']}': product is expired.")
                        else:
                            # Merge if already in cart
                            existing = next((i for i in st.session_state.pos_cart if i["product_id"] == pid), None)
                            current_in_cart = existing["qty"] if existing else 0
                            if current_in_cart + add_qty > int(prod_obj["available_qty"]):
                                st.error(f"Only {prod_obj['available_qty']} unit(s) available.")
                            else:
                                if existing:
                                    existing["qty"] += int(add_qty)
                                else:
                                    st.session_state.pos_cart.append({"product_id": pid, "qty": int(add_qty)})
                                st.rerun()

            with col_right:
                st.subheader("2. Cart Summary & Checkout")
                if st.session_state.pos_cart:
                    cart_display = []
                    for item in st.session_state.pos_cart:
                        p = store["products"][item["product_id"]]
                        cart_display.append({
                            "Product ID": item["product_id"],
                            "Name": p["name"],
                            "Qty": item["qty"],
                            "Unit Price": p["selling_price"],
                            "Line Total": round(item["qty"] * float(p["selling_price"]), 2),
                        })
                    st.dataframe(cart_display, use_container_width=True, hide_index=True)

                    # Preview totals using Module B's calculation helper
                    cust_tier = store["customers"][selected_cust_id].get("membership_type", "Regular")
                    disc_rate = mod_b._get_discount_rate(cust_tier)
                    calc_items = [
                        {"qty": i["qty"], "unit_price": store["products"][i["product_id"]]["selling_price"]}
                        for i in st.session_state.pos_cart
                    ]
                    sub, disc, tax, final_amt = mod_b._calculate_bill_totals(calc_items, disc_rate)

                    m1, m2, m3 = st.columns(3)
                    m1.metric("Subtotal", f"Rs. {sub:.2f}")
                    m2.metric(f"Discount ({int(disc_rate*100)}%)", f"-Rs. {disc:.2f}")
                    m3.metric("Final Total (incl. GST)", f"Rs. {final_amt:.2f}")

                    c_date, c_id = st.columns(2)
                    sale_date_input = c_date.date_input("Sale Date", value=date.today())
                    custom_bill_id = c_id.text_input("Bill ID (Optional)", placeholder="Auto-generated")

                    b_checkout, b_clear = st.columns([2, 1])
                    with b_checkout:
                        if st.button("✅ Finalize & Generate Bill", use_container_width=True):
                            try:
                                bill = mod_b.create_sale_bill(
                                    store,
                                    customer_id=selected_cust_id,
                                    cart_items=st.session_state.pos_cart,
                                    sale_date=sale_date_input.isoformat(),
                                    bill_id=custom_bill_id.strip() or None,
                                )
                                st.session_state.pos_cart = []
                                persist_store()
                                st.success(f"Bill {bill['bill_id']} created successfully!")
                                st.code(mod_b.format_customer_bill(store, bill["bill_id"]), language="text")
                            except mod_b.TransactionError as exc:
                                st.error(str(exc))
                    with b_clear:
                        if st.button("Clear Cart", use_container_width=True):
                            st.session_state.pos_cart = []
                            st.rerun()
                else:
                    st.info("Your cart is empty. Add products from the left panel.")

    with tab_receipts:
        if not store["sales"]:
            st.info("No sales bills recorded yet.")
        else:
            bills_table = [
                {
                    "Bill ID": b["bill_id"],
                    "Date": b["sale_date"],
                    "Customer ID": b["customer_id"],
                    "Status": b["status"],
                    "Net Amount": b["final_amount"],
                    "Refunded": b.get("refund_amount", 0.0),
                }
                for b in store["sales"]
            ]
            st.dataframe(bills_table, use_container_width=True, hide_index=True)

            bill_ids = [b["bill_id"] for b in store["sales"]]
            chosen_bill = st.selectbox("Inspect Formatted Receipt", bill_ids)
            if chosen_bill:
                st.code(mod_b.format_customer_bill(store, chosen_bill), language="text")


# ===========================================================================
# 3. PURCHASES & RETURNS (Module B)
# ===========================================================================
elif nav_section == "Purchases & Returns":
    st.title("Purchases, Returns & Cancellations")
    st.caption("Restock inventory from suppliers or process item returns and bill cancellations")

    tab_pur, tab_ret, tab_cancel = st.tabs(
        ["Record Supplier Purchase", "Return Sale Item", "Cancel Full Bill"]
    )

    with tab_pur:
        col_p1, col_p2 = st.columns([1, 1.2])
        with col_p1:
            if not store["suppliers"] or not store["products"]:
                st.warning("Add suppliers and products in Master Catalog first.")
            else:
                with st.form("record_purchase_form"):
                    sup_map = {f"{sid} — {s['name']}": sid for sid, s in store["suppliers"].items()}
                    prod_map = {f"{pid} — {p['name']} (Stock: {p['available_qty']})": pid for pid, p in store["products"].items()}

                    sel_sup = st.selectbox("Supplier", list(sup_map.keys()))
                    sel_prod = st.selectbox("Product", list(prod_map.keys()))
                    qty_pur = st.number_input("Quantity Purchased", min_value=1, value=10, step=1)
                    unit_cost = st.number_input("Unit Cost (Rs.)", min_value=0.01, value=50.0, step=1.0)
                    pur_date = st.date_input("Purchase Date", value=date.today())
                    pur_id = st.text_input("Purchase ID (Optional)", placeholder="Auto-generated")

                    if st.form_submit_button("Record Purchase & Restock", use_container_width=True):
                        try:
                            pur = mod_b.record_purchase(
                                store,
                                supplier_id=sup_map[sel_sup],
                                product_id=prod_map[sel_prod],
                                qty_purchased=int(qty_pur),
                                unit_cost=float(unit_cost),
                                purchase_date=pur_date.isoformat(),
                                purchase_id=pur_id.strip() or None,
                            )
                            persist_store()
                            st.success(f"Purchase {pur['purchase_id']} recorded. Stock updated!")
                        except mod_b.TransactionError as exc:
                            st.error(str(exc))

        with col_p2:
            st.subheader("Supplier Purchase Summary")
            sup_filter = st.selectbox(
                "Filter by Supplier",
                ["ALL"] + list(store["suppliers"].keys()),
            )
            try:
                summary_txt = mod_b.format_supplier_purchase_summary(
                    store, None if sup_filter == "ALL" else sup_filter
                )
                st.code(summary_txt, language="text")
            except mod_b.TransactionError as exc:
                st.error(str(exc))

    with tab_ret:
        active_bills = [b for b in store["sales"] if b["status"].casefold() != "cancelled" and b["items"]]
        if not active_bills:
            st.info("No active bills with returnable items available.")
        else:
            b_ids = [b["bill_id"] for b in active_bills]
            ret_bill_id = st.selectbox("Select Bill for Item Return", b_ids)
            bill_obj = next(b for b in active_bills if b["bill_id"] == ret_bill_id)

            item_choices = {
                f"{i['product_id']} — {store['products'].get(i['product_id'], {}).get('name', i['product_id'])} (Active Qty: {i['qty']})": i
                for i in bill_obj["items"]
            }
            with st.form("return_item_form"):
                chosen_item_label = st.selectbox("Item to Return", list(item_choices.keys()))
                chosen_item = item_choices[chosen_item_label]
                ret_qty = st.number_input(
                    "Quantity to Return",
                    min_value=1,
                    max_value=int(chosen_item["qty"]),
                    value=1,
                    step=1,
                )
                ret_cond = st.selectbox("Return Condition", list(mod_b.VALID_RETURN_CONDITIONS))
                if st.form_submit_button("Process Item Return", use_container_width=True):
                    try:
                        res = mod_b.return_sale_item(
                            store,
                            bill_id=ret_bill_id,
                            product_id=chosen_item["product_id"],
                            qty_to_return=int(ret_qty),
                            return_condition=ret_cond,
                        )
                        persist_store()
                        st.success(
                            f"Returned {res['qty_returned']} x {res['product_id']}. "
                            f"Refund: Rs. {res['refund_amount']:.2f} | {res['note']}"
                        )
                    except mod_b.TransactionError as exc:
                        st.error(str(exc))

    with tab_cancel:
        cancellable_bills = [b["bill_id"] for b in store["sales"] if b["status"].casefold() != "cancelled"]
        if not cancellable_bills:
            st.info("No active bills available to cancel.")
        else:
            with st.form("cancel_bill_form"):
                cancel_id = st.selectbox("Select Bill ID to Cancel", cancellable_bills)
                cancel_cond = st.selectbox("Returned Items Condition", list(mod_b.VALID_RETURN_CONDITIONS))
                if st.form_submit_button("Cancel Entire Bill", use_container_width=True):
                    try:
                        res = mod_b.cancel_sale_bill(store, cancel_id, item_condition=cancel_cond)
                        persist_store()
                        st.success(f"Bill {res['bill_id']} cancelled. Refund: Rs. {res['refund_amount']:.2f}")
                    except mod_b.TransactionError as exc:
                        st.error(str(exc))


# ===========================================================================
# 4. MASTER CATALOG (Module A + Validators)
# ===========================================================================
elif nav_section == "Master Catalog":
    st.title("Master Catalog Management")
    st.caption("Manage products, suppliers, and customers with full relational integrity")

    tab_prod, tab_sup, tab_cust = st.tabs(["Products", "Suppliers", "Customers"])

    # --- PRODUCTS ---
    with tab_prod:
        col_search, col_field = st.columns([2, 1])
        q_prod = col_search.text_input("Search Products", placeholder="ID, name, category, or supplier...")
        f_prod = col_field.selectbox("Search Field", ["all", "product_id", "name", "category", "supplier_id"])

        prod_list = mod_a.search_products(store, q_prod, f_prod) if q_prod else mod_a.display_products(store)
        st.dataframe(prod_list, use_container_width=True, hide_index=True)

        c_add, c_upd, c_del = st.tabs(["Add Product", "Update Product", "Delete Product"])
        with c_add:
            with st.form("add_product_form", clear_on_submit=True):
                r1a, r1b, r1c = st.columns(3)
                pid = r1a.text_input("Product ID*", placeholder="P001")
                pname = r1b.text_input("Product Name*")
                pcat = r1c.text_input("Category*", placeholder="Dairy")

                r2a, r2b, r2c = st.columns(3)
                punit = r2a.text_input("Unit", placeholder="1L / 500g / pcs")
                pprice = r2b.number_input("Selling Price*", min_value=0.01, value=10.0)
                pqty = r2c.number_input("Available Qty*", min_value=0, value=0, step=1)

                r3a, r3b, r3c = st.columns(3)
                preorder = r3a.number_input("Reorder Level*", min_value=0, value=5, step=1)
                pexp = r3b.text_input("Expiry Date (YYYY-MM-DD)", placeholder="Leave blank if none")
                psup = r3c.selectbox("Supplier ID", [""] + list(store["suppliers"].keys()))

                if st.form_submit_button("Add Product", use_container_width=True):
                    new_prod = {
                        "product_id": pid.strip(),
                        "name": pname.strip(),
                        "category": pcat.strip(),
                        "unit": punit.strip(),
                        "selling_price": float(pprice),
                        "available_qty": int(pqty),
                        "reorder_level": int(preorder),
                        "expiry_date": pexp.strip(),
                        "supplier_id": psup.strip(),
                    }
                    if mod_a.add_product(store, new_prod):
                        persist_store()
                        st.success(f"Product '{pid}' added.")
                        st.rerun()
                    else:
                        st.error("Failed to add product. Check duplicate ID, required fields, date format, or supplier.")

        with c_upd:
            if store["products"]:
                upd_pid = st.selectbox("Select Product to Update", list(store["products"].keys()))
                curr = store["products"][upd_pid]
                with st.form("upd_product_form"):
                    u1, u2 = st.columns(2)
                    u_name = u1.text_input("Name", value=curr.get("name", ""))
                    u_cat = u2.text_input("Category", value=curr.get("category", ""))
                    u3, u4, u5 = st.columns(3)
                    u_price = u3.number_input("Selling Price", min_value=0.01, value=float(curr.get("selling_price", 1.0)))
                    u_qty = u4.number_input("Available Qty", min_value=0, value=int(curr.get("available_qty", 0)), step=1)
                    u_reord = u5.number_input("Reorder Level", min_value=0, value=int(curr.get("reorder_level", 0)), step=1)
                    u6, u7 = st.columns(2)
                    u_exp = u6.text_input("Expiry Date (YYYY-MM-DD)", value=curr.get("expiry_date", ""))
                    sup_keys = [""] + list(store["suppliers"].keys())
                    curr_sup = curr.get("supplier_id", "")
                    u_sup = u7.selectbox("Supplier ID", sup_keys, index=sup_keys.index(curr_sup) if curr_sup in sup_keys else 0)

                    if st.form_submit_button("Save Product Changes", use_container_width=True):
                        updates = {
                            "name": u_name.strip(),
                            "category": u_cat.strip(),
                            "selling_price": float(u_price),
                            "available_qty": int(u_qty),
                            "reorder_level": int(u_reord),
                            "expiry_date": u_exp.strip(),
                            "supplier_id": u_sup.strip(),
                        }
                        if mod_a.update_product(store, upd_pid, updates):
                            persist_store()
                            st.success(f"Product '{upd_pid}' updated.")
                            st.rerun()
                        else:
                            st.error("Update failed. Check validation rules.")

        with c_del:
            if store["products"]:
                with st.form("del_product_form"):
                    del_pid = st.selectbox("Select Product to Delete", list(store["products"].keys()))
                    if st.form_submit_button("Delete Product", use_container_width=True):
                        if mod_a.delete_product(store, del_pid):
                            persist_store()
                            st.success(f"Product '{del_pid}' deleted.")
                            st.rerun()
                        else:
                            st.error("Cannot delete product: it is referenced in purchase or sales history.")

    # --- SUPPLIERS ---
    with tab_sup:
        q_sup = st.text_input("Search Suppliers", placeholder="Search by Supplier ID or Name...")
        sup_list = mod_a.search_suppliers(store, q_sup) if q_sup else mod_a.display_suppliers(store)
        st.dataframe(sup_list, use_container_width=True, hide_index=True)

        s_add, s_upd, s_del = st.tabs(["Add Supplier", "Update Supplier", "Delete Supplier"])
        with s_add:
            with st.form("add_sup_form", clear_on_submit=True):
                sa1, sa2 = st.columns(2)
                sid = sa1.text_input("Supplier ID*", placeholder="SUP01")
                sname = sa2.text_input("Supplier Name*")
                sa3, sa4 = st.columns(2)
                scontact = sa3.text_input("Contact")
                scats = sa4.text_input("Supplied Categories")
                saddr = st.text_input("Address")
                if st.form_submit_button("Add Supplier", use_container_width=True):
                    if mod_a.add_supplier(store, {
                        "supplier_id": sid.strip(),
                        "name": sname.strip(),
                        "contact": scontact.strip(),
                        "address": saddr.strip(),
                        "supplied_categories": scats.strip(),
                    }):
                        persist_store()
                        st.success(f"Supplier '{sid}' added.")
                        st.rerun()
                    else:
                        st.error("Invalid or duplicate Supplier ID / missing Name.")

        with s_upd:
            if store["suppliers"]:
                upd_sid = st.selectbox("Select Supplier to Update", list(store["suppliers"].keys()))
                scurr = store["suppliers"][upd_sid]
                with st.form("upd_sup_form"):
                    us_name = st.text_input("Name", value=scurr.get("name", ""))
                    us_contact = st.text_input("Contact", value=scurr.get("contact", ""))
                    us_addr = st.text_input("Address", value=scurr.get("address", ""))
                    us_cats = st.text_input("Supplied Categories", value=scurr.get("supplied_categories", ""))
                    if st.form_submit_button("Update Supplier", use_container_width=True):
                        if mod_a.update_supplier(store, upd_sid, {
                            "name": us_name.strip(),
                            "contact": us_contact.strip(),
                            "address": us_addr.strip(),
                            "supplied_categories": us_cats.strip(),
                        }):
                            persist_store()
                            st.success("Supplier updated.")
                            st.rerun()
                        else:
                            st.error("Update failed.")

        with s_del:
            if store["suppliers"]:
                with st.form("del_sup_form"):
                    del_sid = st.selectbox("Select Supplier to Delete", list(store["suppliers"].keys()))
                    if st.form_submit_button("Delete Supplier", use_container_width=True):
                        if mod_a.delete_supplier(store, del_sid):
                            persist_store()
                            st.success("Supplier deleted.")
                            st.rerun()
                        else:
                            st.error("Cannot delete supplier: linked to existing products or purchases.")

    # --- CUSTOMERS ---
    with tab_cust:
        q_cust = st.text_input("Search Customers", placeholder="Search by Customer ID or Name...")
        cust_list = mod_a.search_customers(store, q_cust) if q_cust else mod_a.display_customers(store)
        st.dataframe(cust_list, use_container_width=True, hide_index=True)

        cu_add, cu_upd, cu_del = st.tabs(["Add Customer", "Update Customer", "Delete Customer"])
        with cu_add:
            with st.form("add_cust_form", clear_on_submit=True):
                ca1, ca2 = st.columns(2)
                cid = ca1.text_input("Customer ID*", placeholder="C001")
                cname = ca2.text_input("Customer Name*")
                ca3, ca4 = st.columns(2)
                ccontact = ca3.text_input("Contact")
                cmem = ca4.selectbox("Membership Type", ["Regular", "Silver", "Gold"])
                if st.form_submit_button("Add Customer", use_container_width=True):
                    if mod_a.add_customer(store, {
                        "customer_id": cid.strip(),
                        "name": cname.strip(),
                        "contact": ccontact.strip(),
                        "membership_type": cmem,
                    }):
                        persist_store()
                        st.success(f"Customer '{cid}' added.")
                        st.rerun()
                    else:
                        st.error("Invalid or duplicate Customer ID / missing Name.")

        with cu_upd:
            if store["customers"]:
                upd_cid = st.selectbox("Select Customer to Update", list(store["customers"].keys()))
                ccurr = store["customers"][upd_cid]
                with st.form("upd_cust_form"):
                    uc_name = st.text_input("Name", value=ccurr.get("name", ""))
                    uc_contact = st.text_input("Contact", value=ccurr.get("contact", ""))
                    tiers = ["Regular", "Silver", "Gold"]
                    curr_t = ccurr.get("membership_type", "Regular")
                    uc_mem = st.selectbox("Membership Type", tiers, index=tiers.index(curr_t) if curr_t in tiers else 0)
                    if st.form_submit_button("Update Customer", use_container_width=True):
                        if mod_a.update_customer(store, upd_cid, {
                            "name": uc_name.strip(),
                            "contact": uc_contact.strip(),
                            "membership_type": uc_mem,
                        }):
                            persist_store()
                            st.success("Customer updated.")
                            st.rerun()
                        else:
                            st.error("Update failed.")

        with cu_del:
            if store["customers"]:
                with st.form("del_cust_form"):
                    del_cid = st.selectbox("Select Customer to Delete", list(store["customers"].keys()))
                    if st.form_submit_button("Delete Customer", use_container_width=True):
                        if mod_a.delete_customer(store, del_cid):
                            persist_store()
                            st.success("Customer deleted.")
                            st.rerun()
                        else:
                            st.error("Cannot delete customer: customer has existing sales bills.")


# ===========================================================================
# 5. REPORTS & DATA (Module D)
# ===========================================================================
elif nav_section == "Reports & Data":
    st.title("Reports & Data Exports")
    st.caption("Generate formatted audit reports and export directly to disk or download")

    report_type = st.selectbox(
        "Select Report",
        [
            "Overall Store Summary Report",
            "Product-Wise Stock & Sales Report",
            "Supplier-Wise Purchase Report",
            "Customer-Wise Billing Report",
        ],
    )

    if report_type == "Overall Store Summary Report":
        days_win = st.number_input("Near-Expiry Alert Window (Days)", min_value=0, max_value=90, value=7)
        report_txt = mod_d.generate_overall_store_report(store, near_expiry_days=int(days_win))
        base_name = "overall_store_report"

    elif report_type == "Product-Wise Stock & Sales Report":
        report_txt = mod_d.generate_product_stock_sales_report(store)
        base_name = "product_stock_sales"

    elif report_type == "Supplier-Wise Purchase Report":
        sup_opt = st.selectbox("Filter Supplier", ["ALL"] + list(store["suppliers"].keys()))
        report_txt = mod_d.generate_supplier_purchase_report(store, None if sup_opt == "ALL" else sup_opt)
        base_name = "supplier_purchases"

    else:
        cust_opt = st.selectbox("Filter Customer", ["ALL"] + list(store["customers"].keys()))
        report_txt = mod_d.generate_customer_billing_report(store, None if cust_opt == "ALL" else cust_opt)
        base_name = "customer_billing"

    st.code(report_txt, language="text")

    col_d1, col_d2 = st.columns(2)
    with col_d1:
        st.download_button(
            label="⬇️ Download Report (.txt)",
            data=report_txt,
            file_name=f"{base_name}_{date.today().isoformat()}.txt",
            mime="text/plain",
            use_container_width=True,
        )
    with col_d2:
        if st.button("📁 Export Report to data/reports/", use_container_width=True):
            saved_path = mod_d.export_report_to_file(report_txt, base_name, data_dir=st.session_state.data_dir)
            st.success(f"Exported to `{saved_path}`")