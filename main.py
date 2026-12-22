"""
GreenBasket - Grocery Store Inventory & Sales Analytics System
File: main.py (Run this file in Python IDLE)

Connects:
- Module A: module_a_master.py        (Product, Supplier & Customer Management)
- Module B: module_b_transactions.py  (Purchases, Sales, Billing & Returns)
- Module C: module_c_analytics.py     (Sales & Inventory Analytics)
- Module D: module_d_storage.py & module_d_reports.py (CSV/JSON Storage & Reports)
"""

from module_d_storage import DEFAULT_DATA_DIR, load_all_data, save_all_data
from module_d_reports import menu_reports


try:
    import module_a_master as mod_a
    _run_a = getattr(mod_a, "menu_master_data", None) or getattr(mod_a, "run_module_a", None)
except ImportError:
    _run_a = None

try:
    import module_b_transactions as mod_b
    _run_b = getattr(mod_b, "menu_transactions", None) or getattr(mod_b, "run_module_b", None)
except ImportError:
    _run_b = None

try:
    import module_c_analytics as mod_c
    _run_c = getattr(mod_c, "menu_analytics", None) or getattr(mod_c, "run_module_c", None)
except ImportError:
    _run_c = None


def _print_banner(store):
    print("\n" + "=" * 56)
    print("   GREENBASKET - GROCERY INVENTORY & SALES ANALYTICS")
    print("=" * 56)
    print(
        f"  Loaded: {len(store['products'])} Products | "
        f"{len(store['suppliers'])} Suppliers | "
        f"{len(store['customers'])} Customers"
    )
    print(
        f"          {len(store['purchases'])} Purchases | "
        f"{len(store['sales'])} Sales Bills"
    )
    print("=" * 56)


def main(data_dir=DEFAULT_DATA_DIR):
    """Loads saved CSV/JSON data on startup and launches the main menu."""
    try:
        store = load_all_data(data_dir)
    except Exception as exc:
        print(f"[Error] Could not load saved data: {exc}")
        return

    persist = lambda current_store: save_all_data(current_store, data_dir)

    while True:
        _print_banner(store)
        print("  1. Product, Supplier & Customer Management  (Part A)")
        print("  2. Purchase, Sales & Billing Management     (Part B)")
        print("  3. Sales & Inventory Analytics              (Part C)")
        print("  4. Reports & Data Management                (Part D)")
        print("  5. Save All Data Now")
        print("  0. Save & Exit")
        print("-" * 56)

        choice = input("Select an option (0-5): ").strip()

        if choice == "1":
            if _run_a is None:
                print(
                    "\n[Info] 'module_a_master.py' was not found in this folder.\n"
                    "Place Teammate A's file here (exposing menu_master_data or run_module_a)."
                )
            else:
                try:
                    _run_a(store)
                    persist(store)
                except Exception as exc:
                    print(f"\n[Module A Error] {exc}")

        elif choice == "2":
            if _run_b is None:
                print("\n[Error] 'module_b_transactions.py' was not found in this folder.")
            else:
                try:
                    _run_b(store, on_change=persist)
                except Exception as exc:
                    print(f"\n[Module B Error] {exc}")

        elif choice == "3":
            if _run_c is None:
                print("\n[Error] 'module_c_analytics.py' was not found in this folder.")
            else:
                try:
                    _run_c(store)
                except Exception as exc:
                    print(f"\n[Module C Error] {exc}")

        elif choice == "4":
            try:
                menu_reports(store, data_dir=data_dir, save_callback=persist)
            except Exception as exc:
                print(f"\n[Module D Error] {exc}")

        elif choice == "5":
            try:
                persist(store)
                print("\n[OK] All records saved to CSV and JSON files.")
            except Exception as exc:
                print(f"\n[Save Error] {exc}")

        elif choice == "0":
            try:
                persist(store)
                print("\n[OK] All data saved. Thank you for using GreenBasket!")
            except Exception as exc:
                print(f"\n[Save Error on Exit] {exc}")
            break

        else:
            print("[Invalid] Please choose a number from 0 to 5.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nExiting GreenBasket.")