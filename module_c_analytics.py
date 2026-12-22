        """Read-only sales and inventory analytics for the shared in-memory store.

The module expects ``store`` to contain product and supplier dictionaries and
purchase and sales lists, as defined in the team's shared data contract.
Cancelled bills are excluded from metrics; returned bills remain included
because the shared contract does not define whether returns reverse a bill or
adjust its individual items.
"""

from collections import Counter, defaultdict
from datetime import date
import math
from typing import Any, Dict, List, Mapping, Tuple


def _store_data(
    store: Mapping[str, Any],
) -> Tuple[Mapping[str, Any], Mapping[str, Any], List[Any], List[Any]]:
    """Validate and return the shared collections without mutating them."""
    if not isinstance(store, Mapping):
        raise TypeError("store must be a mapping with the shared store keys")

    products = store["products"]
    suppliers = store["suppliers"]
    purchases = store["purchases"]
    sales = store["sales"]

    if not isinstance(products, Mapping):
        raise TypeError("store['products'] must be a mapping")
    if not isinstance(suppliers, Mapping):
        raise TypeError("store['suppliers'] must be a mapping")
    if not isinstance(purchases, list):
        raise TypeError("store['purchases'] must be a list")
    if not isinstance(sales, list):
        raise TypeError("store['sales'] must be a list")

    return products, suppliers, purchases, sales


def _number(value: Any, label: str, allow_zero: bool = True) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError("{} must be a number".format(label))
    if not math.isfinite(value):
        raise ValueError("{} must be finite".format(label))
    if value < 0 or (not allow_zero and value == 0):
        qualifier = "non-negative" if allow_zero else "positive"
        raise ValueError("{} must be {}".format(label, qualifier))
    return float(value)


def _valid_sales(sales: List[Mapping[str, Any]]) -> List[Mapping[str, Any]]:
    """Return all bills except cancelled ones."""
    for sale in sales:
        if not isinstance(sale, Mapping):
            raise TypeError("each sales entry must be a mapping")
        if not isinstance(sale["status"], str):
            raise TypeError("each sale status must be a string")
    return list(filter(lambda sale: sale["status"].casefold() != "cancelled", sales))


def _sale_items(sale: Mapping[str, Any]) -> List[Mapping[str, Any]]:
    items = sale["items"]
    if not isinstance(items, list):
        raise TypeError("sale items must be a list")
    for item in items:
        if not isinstance(item, Mapping):
            raise TypeError("each sale item must be a mapping")
    return items


def _item_quantity(item: Mapping[str, Any]) -> float:
    return _number(item["qty"], "sale item quantity", allow_zero=False)


def _item_unit_price(item: Mapping[str, Any]) -> float:
    return _number(item["unit_price"], "sale item unit_price")


def _bill_amount(sale: Mapping[str, Any]) -> float:
    return _number(sale["final_amount"], "sale final_amount")


def _product_name(products: Mapping[str, Any], product_id: Any) -> str:
    product = products.get(product_id)
    if product is None:
        return str(product_id)
    if not isinstance(product, Mapping):
        raise TypeError("each product entry must be a mapping")
    return str(product.get("name", product_id))


def _product_expiry(product: Mapping[str, Any]) -> Any:
    expiry_date = product.get("expiry_date", "")
    if expiry_date in (None, ""):
        return None
    if not isinstance(expiry_date, str):
        raise TypeError("product expiry_date must be a YYYY-MM-DD string or blank")
    try:
        return date.fromisoformat(expiry_date)
    except ValueError as exc:
        raise ValueError(
            "invalid product expiry_date {!r}; expected YYYY-MM-DD".format(expiry_date)
        ) from exc


def _product_inventory(product: Mapping[str, Any]) -> Tuple[float, float]:
    quantity = _number(product["available_qty"], "product available_qty")
    price = _number(product["selling_price"], "product selling_price")
    return quantity, price


def _sales_quantity_by_product(
    valid_sales: List[Mapping[str, Any]],
) -> Counter:
    quantities = Counter()
    for sale in valid_sales:
        for item in _sale_items(sale):
            quantities[item["product_id"]] += _item_quantity(item)
    return quantities


def top_and_least_selling_products(
    store: Mapping[str, Any], n: int = 3
) -> Dict[str, List[Dict[str, Any]]]:
    """Return the top and least sold products, including products with no sales."""
    if isinstance(n, bool) or not isinstance(n, int) or n <= 0:
        raise ValueError("n must be a positive integer")
    products, _, _, sales = _store_data(store)
    quantities = _sales_quantity_by_product(_valid_sales(sales))

    ranked = [
        {
            "product_id": product_id,
            "name": _product_name(products, product_id),
            "quantity_sold": quantities[product_id],
        }
        for product_id in products
    ]
    return {
        "top_selling": sorted(
            ranked, key=lambda product: (-product["quantity_sold"], str(product["product_id"]))
        )[:n],
        "least_selling": sorted(
            ranked, key=lambda product: (product["quantity_sold"], str(product["product_id"]))
        )[:n],
    }


def financial_summary(store: Mapping[str, Any]) -> Dict[str, float]:
    """Return sales revenue, purchase expenditure, and gross margin."""
    _, _, purchases, sales = _store_data(store)
    valid_sales = _valid_sales(sales)
    sales_revenue = sum(map(_bill_amount, valid_sales))

    purchase_expenditure = 0.0
    for purchase in purchases:
        if not isinstance(purchase, Mapping):
            raise TypeError("each purchase entry must be a mapping")
        quantity = _number(purchase["qty_purchased"], "purchase qty_purchased")
        unit_cost = _number(purchase["unit_cost"], "purchase unit_cost")
        purchase_expenditure += quantity * unit_cost

    sales_revenue = round(sales_revenue, 2)
    purchase_expenditure = round(purchase_expenditure, 2)
    return {
        "total_sales_revenue": sales_revenue,
        "total_purchase_expenditure": purchase_expenditure,
        "gross_margin": round(sales_revenue - purchase_expenditure, 2),
    }


def highest_revenue_products(store: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """Rank products by the total value of their sold line items."""
    products, _, _, sales = _store_data(store)
    revenue_by_product = defaultdict(float)
    for sale in _valid_sales(sales):
        for item in _sale_items(sale):
            revenue_by_product[item["product_id"]] += (
                _item_quantity(item) * _item_unit_price(item)
            )

    ranked = [
        {
            "product_id": product_id,
            "name": _product_name(products, product_id),
            "revenue": round(revenue, 2),
        }
        for product_id, revenue in revenue_by_product.items()
    ]
    return sorted(
        ranked, key=lambda product: (-product["revenue"], str(product["product_id"]))
    )


def bill_metrics(store: Mapping[str, Any]) -> Dict[str, Any]:
    """Return valid bill count and average bill value."""
    _, _, _, sales = _store_data(store)
    valid_sales = _valid_sales(sales)
    amounts = list(map(_bill_amount, valid_sales))
    count = len(amounts)
    return {
        "valid_bills_processed": count,
        "average_bill_value": round(sum(amounts) / count, 2) if count else 0.0,
    }


def category_summary(store: Mapping[str, Any]) -> Dict[str, Dict[str, Any]]:
    """Summarize sales and unexpired inventory by product category.

    ``inventory_count`` is the sum of available units. ``inventory_value`` is
    those units valued at the products' current selling prices.
    """
    products, _, _, sales = _store_data(store)
    summary = defaultdict(
        lambda: {
            "sales_revenue": 0.0,
            "units_sold": 0.0,
            "inventory_count": 0.0,
            "inventory_value": 0.0,
            "inventory_product_count": 0,
        }
    )

    for product_id, product in products.items():
        if not isinstance(product, Mapping):
            raise TypeError("each product entry must be a mapping")
        category = str(product["category"])
        current_date = date.today()
        expiry = _product_expiry(product)
        if expiry is None or expiry >= current_date:
            quantity, price = _product_inventory(product)
            category_data = summary[category]
            category_data["inventory_count"] += quantity
            category_data["inventory_value"] += quantity * price
            category_data["inventory_product_count"] += 1

    for sale in _valid_sales(sales):
        for item in _sale_items(sale):
            product_id = item["product_id"]
            product = products.get(product_id)
            category = str(product["category"]) if product is not None else "Unknown"
            if product is not None and not isinstance(product, Mapping):
                raise TypeError("each product entry must be a mapping")
            category_data = summary[category]
            quantity = _item_quantity(item)
            category_data["units_sold"] += quantity
            category_data["sales_revenue"] += quantity * _item_unit_price(item)

    return {
        category: {
            "sales_revenue": round(values["sales_revenue"], 2),
            "units_sold": values["units_sold"],
            "inventory_count": values["inventory_count"],
            "inventory_value": round(values["inventory_value"], 2),
            "inventory_product_count": values["inventory_product_count"],
        }
        for category, values in summary.items()
    }


def stock_and_expiry_alerts(
    store: Mapping[str, Any], days: int = 7
) -> Dict[str, Any]:
    """List low-stock, near-expiry, and expired products.

    Near-expiry counts include items expiring from today through ``days`` days
    ahead; expired items are listed separately.
    """
    if isinstance(days, bool) or not isinstance(days, int) or days < 0:
        raise ValueError("days must be a non-negative integer")
    products, _, _, _ = _store_data(store)
    today = date.today()
    cutoff = date.fromordinal(today.toordinal() + days)
    low_stock = []
    near_expiry = []
    expired = []

    for product_id, product in products.items():
        if not isinstance(product, Mapping):
            raise TypeError("each product entry must be a mapping")
        quantity = _number(product["available_qty"], "product available_qty")
        reorder_level = _number(product["reorder_level"], "product reorder_level")
        name = _product_name(products, product_id)
        if quantity <= reorder_level:
            low_stock.append(
                {"product_id": product_id, "name": name, "available_qty": quantity}
            )

        expiry = _product_expiry(product)
        if expiry is not None and expiry < today:
            expired.append(
                {
                    "product_id": product_id,
                    "name": name,
                    "expiry_date": expiry.isoformat(),
                }
            )
        elif expiry is not None and expiry <= cutoff:
            near_expiry.append(
                {
                    "product_id": product_id,
                    "name": name,
                    "expiry_date": expiry.isoformat(),
                    "days_remaining": (expiry - today).days,
                }
            )

    return {
        "low_stock_count": len(low_stock),
        "low_stock_products": low_stock,
        "near_expiry_count": len(near_expiry),
        "near_expiry_products": near_expiry,
        "expired_count": len(expired),
        "expired_products": expired,
    }


def top_suppliers_by_purchase(store: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """Rank suppliers by total purchase expenditure."""
    _, suppliers, purchases, _ = _store_data(store)
    expenditure_by_supplier = defaultdict(float)
    for purchase in purchases:
        if not isinstance(purchase, Mapping):
            raise TypeError("each purchase entry must be a mapping")
        expenditure_by_supplier[purchase["supplier_id"]] += (
            _number(purchase["qty_purchased"], "purchase qty_purchased")
            * _number(purchase["unit_cost"], "purchase unit_cost")
        )

    ranked = []
    for supplier_id, expenditure in expenditure_by_supplier.items():
        supplier = suppliers.get(supplier_id)
        if supplier is not None and not isinstance(supplier, Mapping):
            raise TypeError("each supplier entry must be a mapping")
        ranked.append(
            {
                "supplier_id": supplier_id,
                "name": supplier.get("name", supplier_id)
                if supplier is not None
                else supplier_id,
                "total_purchase_expenditure": round(expenditure, 2),
            }
        )
    return sorted(
        ranked,
        key=lambda supplier: (
            -supplier["total_purchase_expenditure"],
            str(supplier["supplier_id"]),
        ),
    )


def sales_trends(
    store: Mapping[str, Any], period: str = "daily"
) -> List[Dict[str, Any]]:
    """Group valid bill revenue by day, ISO week, or calendar month."""
    if period not in ("daily", "weekly", "monthly"):
        raise ValueError("period must be 'daily', 'weekly', or 'monthly'")
    _, _, _, sales = _store_data(store)
    revenue_by_period = defaultdict(float)

    for sale in _valid_sales(sales):
        try:
            sale_date = date.fromisoformat(sale["sale_date"])
        except (TypeError, ValueError) as exc:
            raise ValueError(
                "invalid sale_date {!r}; expected YYYY-MM-DD".format(sale["sale_date"])
            ) from exc

        if period == "daily":
            period_key = sale_date.isoformat()
        elif period == "weekly":
            iso_year, iso_week, _ = sale_date.isocalendar()
            period_key = "{}-W{:02d}".format(iso_year, iso_week)
        else:
            period_key = sale_date.strftime("%Y-%m")
        revenue_by_period[period_key] += _bill_amount(sale)

    return [
        {"period": period_key, "revenue": round(revenue, 2)}
        for period_key, revenue in sorted(revenue_by_period.items())
    ]


def _print_result(title: str, result: Any) -> None:
    print("\n{}".format(title))
    if isinstance(result, dict):
        for key, value in result.items():
            print("{}: {}".format(key.replace("_", " ").title(), value))
    else:
        for row in result:
            print(row)


def menu_analytics(store: Mapping[str, Any]) -> None:
    """Provide an IDLE-friendly, read-only menu for Member C analytics."""
    actions = {
        "1": ("Top and least selling products", top_and_least_selling_products),
        "2": ("Financial summary", financial_summary),
        "3": ("Highest revenue products", highest_revenue_products),
        "4": ("Bill metrics", bill_metrics),
        "5": ("Category summary", category_summary),
        "6": ("Stock and expiry alerts", stock_and_expiry_alerts),
        "7": ("Top suppliers by purchase", top_suppliers_by_purchase),
    }

    while True:
        print(
            "\nAnalytics\n"
            "1. Top and least selling products\n"
            "2. Financial summary\n"
            "3. Highest revenue products\n"
            "4. Bill metrics\n"
            "5. Category summary\n"
            "6. Stock and expiry alerts\n"
            "7. Top suppliers by purchase\n"
            "8. Sales trends\n"
            "0. Back"
        )
        choice = input("Choose an option: ").strip()
        if choice == "0":
            return
        if choice == "8":
            period = input("Period (daily, weekly, monthly): ").strip().lower()
            _print_result(
                "Sales trends ({})".format(period), sales_trends(store, period)
            )
        elif choice in actions:
            title, action = actions[choice]
            _print_result(title, action(store))
        else:
            print("Invalid option. Choose 0 through 8.")


def run_module_c(store: Mapping[str, Any]) -> None:
    """Compatibility entry point matching the team's shared menu convention."""
    menu_analytics(store)
