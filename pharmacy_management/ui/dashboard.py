"""
================================================================================
Pharmacy Management System - Main Dashboard & Navigation Shell
================================================================================
Module: pharmacy_management.ui.dashboard
Quality Objective: Q10 - Improve Documentation & Stakeholder Separation

Description:
    Renders the master application shell with role-isolated navigation menus,
    defensive RBAC screen routing, and three specialized stakeholder dashboards:
      1. Admin Executive Dashboard: Login/Logout activity, Daily Stock Purchased
         & Sold, and Transaction History with Previous Bill fetching.
      2. Pharmacist Clinical Dashboard: Medicine availability checks, expiry
         alerts, and Patient Medicine Assignment / Order queue to Cashier.
      3. Cashier POS Dashboard: Incoming Pharmacist orders, POS checkout launch,
         and completed medicine transactions.
    Zero direct SQL executed in UI.
================================================================================
"""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Callable, Optional
from datetime import datetime, date
from pharmacy_management.config import settings
from pharmacy_management.services.auth_service import auth_service
from pharmacy_management.services.inventory_service import inventory_service
from pharmacy_management.services.report_service import report_service
from pharmacy_management.services.sales_service import sales_service
from pharmacy_management.services.order_service import order_service
from pharmacy_management.models.user import User
from pharmacy_management.utils.helpers import format_currency


class DashboardShell(ttk.Frame):
    """Main application container housing the navigation sidebar, header, and screen router."""

    def __init__(self, parent: tk.Widget, user: User, on_logout: Callable[[], None]):
        """Initializes dashboard shell."""
        super().__init__(parent)
        self.user = user
        self.on_logout = on_logout
        self.pack(fill=tk.BOTH, expand=True)

        self._active_tab_btn = None
        self._current_view = None

        self._init_layout()
        self.show_dashboard_home()

    def _init_layout(self) -> None:
        """Constructs top header, left sidebar, and content area."""
        self.header = tk.Frame(self, bg=settings.THEME["PRIMARY"], height=52)
        self.header.pack(side=tk.TOP, fill=tk.X)
        self.header.pack_propagate(False)

        title_box = tk.Frame(self.header, bg=settings.THEME["PRIMARY"])
        title_box.pack(side=tk.LEFT, padx=15, pady=8)

        tk.Label(
            title_box,
            text=f"⚕ {settings.APP_NAME}",
            font=(settings.THEME["FONT_FAMILY"], 12, "bold"),
            fg=settings.THEME["TEXT_LIGHT"],
            bg=settings.THEME["PRIMARY"]
        ).pack(side=tk.LEFT)

        tk.Label(
            title_box,
            text=f" | {settings.TQM_OBJECTIVE}",
            font=(settings.THEME["FONT_FAMILY"], 9),
            fg=settings.THEME["PRIMARY_LIGHT"],
            bg=settings.THEME["PRIMARY"]
        ).pack(side=tk.LEFT, padx=5)

        user_box = tk.Frame(self.header, bg=settings.THEME["PRIMARY"])
        user_box.pack(side=tk.RIGHT, padx=15, pady=8)

        tk.Label(
            user_box,
            text=f"👤 {self.user.full_name} ({self.user.role})",
            font=(settings.THEME["FONT_FAMILY"], 9, "bold"),
            fg=settings.THEME["TEXT_LIGHT"],
            bg=settings.THEME["PRIMARY"]
        ).pack(side=tk.LEFT, padx=10)

        tk.Button(
            user_box,
            text="❓ Help (F1)",
            font=(settings.THEME["FONT_FAMILY"], 8, "bold"),
            bg=settings.THEME["PRIMARY_HOVER"],
            fg=settings.THEME["TEXT_LIGHT"],
            relief=tk.FLAT,
            cursor="hand2",
            padx=8,
            pady=3,
            command=self.show_help
        ).pack(side=tk.LEFT, padx=5)

        tk.Button(
            user_box,
            text="🚪 Sign Out",
            font=(settings.THEME["FONT_FAMILY"], 8, "bold"),
            bg="#b91c1c",
            fg=settings.THEME["TEXT_LIGHT"],
            relief=tk.FLAT,
            cursor="hand2",
            padx=8,
            pady=3,
            command=self._handle_logout
        ).pack(side=tk.LEFT, padx=5)

        self.work_area = tk.Frame(self, bg=settings.THEME["BACKGROUND"])
        self.work_area.pack(side=tk.BOTTOM, fill=tk.BOTH, expand=True)

        self.sidebar = tk.Frame(
            self.work_area,
            bg=settings.THEME["SURFACE"],
            width=220,
            highlightbackground=settings.THEME["BORDER_LIGHT"],
            highlightthickness=1
        )
        self.sidebar.pack(side=tk.LEFT, fill=tk.Y)
        self.sidebar.pack_propagate(False)

        self.content_container = tk.Frame(self.work_area, bg=settings.THEME["BACKGROUND"])
        self.content_container.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        self._build_sidebar_menu()

    def _build_sidebar_menu(self) -> None:
        """Constructs dynamic navigation menu strictly isolated per stakeholder role."""
        tk.Label(
            self.sidebar,
            text=f"{self.user.role.upper()} MENU",
            font=(settings.THEME["FONT_FAMILY"], 8, "bold"),
            fg=settings.THEME["TEXT_MUTED"],
            bg=settings.THEME["SURFACE"],
            padx=15,
            pady=10
        ).pack(anchor="w")

        self.nav_buttons = {}
        role = self.user.role

        if role == settings.ROLE_CASHIER:
            # Cashier: Medicine transactions, incoming Pharmacist orders, billing & bills history
            items = [
                ("dashboard", "📊 POS Transactions Home", self.show_dashboard_home),
                ("billing", "🛒 Billing / POS Counter", self.show_billing),
                ("history", "🧾 Bills & History", self.show_transaction_history),
                ("customers", "👥 Customers Directory", self.show_customers),
                ("search", "🔍 Quick Search", self.show_search),
                ("help", "❓ Help & FAQ", self.show_help),
            ]
        elif role == settings.ROLE_PHARMACIST:
            # Pharmacist: Check medicine availability, assign to patient & order to Cashier
            items = [
                ("dashboard", "📊 Clinical Dashboard", self.show_dashboard_home),
                ("assign_medicines", "🩺 Assign & Order to Cashier", self.show_assign_medicines),
                ("medicines", "💊 Medicines Availability", self.show_medicines),
                ("inventory", "📦 Inventory & Expiry", self.show_inventory),
                ("purchases", "🚚 Purchases / Restock", self.show_purchases),
                ("suppliers", "🏢 Suppliers", self.show_suppliers),
                ("customers", "👥 Patients / Customers", self.show_customers),
                ("search", "🔍 Search Catalog", self.show_search),
                ("help", "❓ Help & FAQ", self.show_help),
            ]
        else:
            # Administrator: Auth logs, daily stock movement, transaction history, reports, users
            items = [
                ("dashboard", "📊 Executive Dashboard", self.show_dashboard_home),
                ("history", "🧾 Transaction History", self.show_transaction_history),
                ("medicines", "💊 Medicines Catalog", self.show_medicines),
                ("inventory", "📦 Inventory & Expiry", self.show_inventory),
                ("purchases", "🚚 Purchases / Restock", self.show_purchases),
                ("suppliers", "🏢 Suppliers", self.show_suppliers),
                ("search", "🔍 Universal Search", self.show_search),
                ("reports", "📈 Business Reports", self.show_reports),
                ("users", "👤 User Accounts", self.show_users),
                ("help", "❓ Help & FAQ", self.show_help),
            ]

        for key, text, cmd in items:
            btn = tk.Button(
                self.sidebar,
                text=text,
                font=(settings.THEME["FONT_FAMILY"], 9),
                fg=settings.THEME["TEXT_MAIN"],
                bg=settings.THEME["SURFACE"],
                activebackground=settings.THEME["PRIMARY_LIGHT"],
                activeforeground=settings.THEME["PRIMARY"],
                anchor="w",
                relief=tk.FLAT,
                cursor="hand2",
                padx=16,
                pady=7,
                command=lambda k=key, c=cmd: self._select_nav_item(k, c)
            )
            btn.pack(fill=tk.X)
            self.nav_buttons[key] = btn

    def _select_nav_item(self, key: str, cmd: Callable[[], None]) -> None:
        """Highlights active navigation button and switches screen."""
        for k, b in self.nav_buttons.items():
            if k == key:
                b.configure(
                    bg=settings.THEME["PRIMARY_LIGHT"],
                    fg=settings.THEME["PRIMARY"],
                    font=(settings.THEME["FONT_FAMILY"], 9, "bold")
                )
            else:
                b.configure(
                    bg=settings.THEME["SURFACE"],
                    fg=settings.THEME["TEXT_MAIN"],
                    font=(settings.THEME["FONT_FAMILY"], 9)
                )
        cmd()

    def set_content_view(self, view_class, *args, **kwargs) -> tk.Widget:
        """Destroys previous content view and mounts the requested frame cleanly."""
        for child in list(self.content_container.winfo_children()):
            try:
                child.pack_forget()
                child.destroy()
            except Exception:
                pass
        self._current_view = None

        try:
            self.content_container.update_idletasks()
        except Exception:
            pass

        self._current_view = view_class(self.content_container, *args, **kwargs)
        self._current_view.pack(fill=tk.BOTH, expand=True)
        return self._current_view

    def _check_and_show(self, screen_key: str, view_class, *args, **kwargs) -> None:
        """Defensive UI check intercepting unauthorized screen transitions."""
        ok, err = auth_service.can_access_screen(screen_key, self.user)
        if not ok:
            messagebox.showwarning("Access Denied", err)
            return
        self.set_content_view(view_class, *args, **kwargs)

    # Navigation Handlers with Defensive RBAC Verification
    def show_dashboard_home(self) -> None:
        """Mounts the role-tailored dashboard home view."""
        self.set_content_view(DashboardHomeView, shell=self)

    def show_billing(self, order_id: Optional[int] = None) -> None:
        """Mounts the POS counter retail checkout billing view (Cashier)."""
        from pharmacy_management.ui.billing import BillingView
        self._check_and_show("billing", BillingView, user=self.user, order_id=order_id)

    def show_assign_medicines(self) -> None:
        """Mounts the Pharmacist patient assignment & order dispatch view."""
        from pharmacy_management.ui.assign_medicines import AssignMedicinesView
        self._check_and_show("assign_medicines", AssignMedicinesView, user=self.user)

    def show_transaction_history(self) -> None:
        """Mounts the searchable Transaction History & Previous Bills view."""
        from pharmacy_management.ui.transaction_history import TransactionHistoryView
        self._check_and_show("history", TransactionHistoryView, user=self.user)

    def show_medicines(self) -> None:
        """Mounts the pharmaceutical medicine catalog view."""
        from pharmacy_management.ui.medicines import MedicinesView
        self._check_and_show("medicines", MedicinesView, user=self.user)

    def show_inventory(self) -> None:
        """Mounts the warehouse inventory and expiry tracking view."""
        from pharmacy_management.ui.inventory import InventoryView
        self._check_and_show("inventory", InventoryView, user=self.user)

    def show_purchases(self) -> None:
        """Mounts the supplier purchases and restock view."""
        from pharmacy_management.ui.purchases import PurchasesView
        self._check_and_show("purchases", PurchasesView, user=self.user)

    def show_suppliers(self) -> None:
        """Mounts the certified supplier directory view."""
        from pharmacy_management.ui.suppliers import SuppliersView
        self._check_and_show("suppliers", SuppliersView, user=self.user)

    def show_customers(self) -> None:
        """Mounts the customer directory and loyalty view."""
        from pharmacy_management.ui.customers import CustomersView
        self._check_and_show("customers", CustomersView, user=self.user)

    def show_search(self) -> None:
        """Mounts the universal multi-criteria search center."""
        from pharmacy_management.ui.search import SearchView
        self._check_and_show("search", SearchView)

    def show_reports(self) -> None:
        """Mounts the executive Sales, Inventory & Expiry reports view."""
        from pharmacy_management.ui.reports_view import ReportsView
        self._check_and_show("reports", ReportsView, user=self.user)

    def show_users(self) -> None:
        """Mounts the admin user accounts management view."""
        from pharmacy_management.ui.users import UsersView
        self._check_and_show("users", UsersView, user=self.user)

    def show_help(self) -> None:
        """Mounts the in-app searchable FAQ and documentation view."""
        from pharmacy_management.ui.help_faq import HelpFaqView
        self._check_and_show("help", HelpFaqView)

    def _handle_logout(self) -> None:
        """Prompts operator for sign out confirmation."""
        if messagebox.askyesno("Confirm Sign Out", "Are you sure you want to log out of PharmaCare?"):
            auth_service.logout()
            self.on_logout()


class DashboardHomeView(ttk.Frame):
    """Dynamic role-based home view rendering specialized stakeholder dashboards."""

    def __init__(self, parent: tk.Widget, shell: DashboardShell):
        """Initializes dashboard home view according to operator's assigned role."""
        super().__init__(parent)
        self.shell = shell
        self.pack(fill=tk.BOTH, expand=True)

        role = self.shell.user.role
        if role == settings.ROLE_CASHIER:
            self._init_cashier_dashboard()
        elif role == settings.ROLE_PHARMACIST:
            self._init_pharmacist_dashboard()
        else:
            self._init_admin_dashboard()

    # =========================================================================
    # 1. CASHIER ROLE DASHBOARD ("Medicine Transactions & Incoming Orders")
    # =========================================================================
    def _init_cashier_dashboard(self) -> None:
        """Constructs POS-centric medicine transactions dashboard for Cashiers."""
        top_bar = tk.Frame(self, bg=settings.THEME["BACKGROUND"], padx=20, pady=12)
        top_bar.pack(fill=tk.X)

        header_box = tk.Frame(top_bar, bg=settings.THEME["BACKGROUND"])
        header_box.pack(side=tk.LEFT)

        tk.Label(
            header_box,
            text="🛒 Cashier Counter & Medicine Transactions Dashboard",
            font=(settings.THEME["FONT_FAMILY"], 15, "bold"),
            fg=settings.THEME["PRIMARY"],
            bg=settings.THEME["BACKGROUND"]
        ).pack(anchor="w")

        today_str = datetime.now().strftime("%A, %d %B %Y")
        tk.Label(
            header_box,
            text=f"Cashier: {self.shell.user.full_name} | Medicine Billing & Pharmacist Order Counter | {today_str}",
            font=(settings.THEME["FONT_FAMILY"], 9),
            fg=settings.THEME["TEXT_MUTED"],
            bg=settings.THEME["BACKGROUND"]
        ).pack(anchor="w")

        today_date = date.today().isoformat()
        sales_today = report_service.get_sales_analytics(start_date=today_date, end_date=today_date)
        pending_orders = order_service.get_orders(status="Pending", limit=50)

        total_rev = sales_today["total_revenue"]
        total_invoices = sales_today["total_invoices"]
        avg_basket = (total_rev / total_invoices) if total_invoices > 0 else 0.0

        cards_frame = tk.Frame(self, bg=settings.THEME["BACKGROUND"], padx=20, pady=5)
        cards_frame.pack(fill=tk.X)

        self._create_kpi_card(
            cards_frame,
            title="TODAY'S MEDICINE SALES",
            value=format_currency(total_rev),
            subtitle=f"{total_invoices} bills finalized today",
            color=settings.THEME["PRIMARY"]
        )
        self._create_kpi_card(
            cards_frame,
            title="PENDING PHARMACIST ORDERS",
            value=f"{len(pending_orders)} Orders",
            subtitle="Ready for counter checkout",
            color=settings.THEME["WARNING"]
        )
        self._create_kpi_card(
            cards_frame,
            title="INVOICES GENERATED",
            value=f"{total_invoices} Bills",
            subtitle="Today's counter throughput",
            color=settings.THEME["SECONDARY"]
        )
        self._create_kpi_card(
            cards_frame,
            title="AVERAGE BILL VALUE",
            value=format_currency(avg_basket),
            subtitle="Mean medicine transaction",
            color=settings.THEME["SUCCESS"]
        )

        # Quick Actions Bar
        actions_bar = tk.Frame(self, bg=settings.THEME["BACKGROUND"], padx=20, pady=10)
        actions_bar.pack(fill=tk.X)

        tk.Button(
            actions_bar,
            text="➕ New POS Medicine Bill",
            font=(settings.THEME["FONT_FAMILY"], 10, "bold"),
            bg=settings.THEME["PRIMARY"],
            fg=settings.THEME["TEXT_LIGHT"],
            relief=tk.FLAT,
            cursor="hand2",
            padx=14,
            pady=7,
            command=lambda: self.shell.show_billing()
        ).pack(side=tk.LEFT, padx=(0, 8))

        tk.Button(
            actions_bar,
            text="🧾 Fetch Previous Bills",
            font=(settings.THEME["FONT_FAMILY"], 9),
            bg=settings.THEME["SURFACE"],
            fg=settings.THEME["TEXT_MAIN"],
            relief=tk.SOLID,
            bd=1,
            cursor="hand2",
            padx=12,
            pady=7,
            command=self.shell.show_transaction_history
        ).pack(side=tk.LEFT, padx=(0, 8))

        tk.Button(
            actions_bar,
            text="👥 Register Customer",
            font=(settings.THEME["FONT_FAMILY"], 9),
            bg=settings.THEME["SURFACE"],
            fg=settings.THEME["TEXT_MAIN"],
            relief=tk.SOLID,
            bd=1,
            cursor="hand2",
            padx=12,
            pady=7,
            command=self.shell.show_customers
        ).pack(side=tk.LEFT, padx=(0, 8))

        # Split Workspace: Incoming Pharmacist Orders (Left) & Recent Completed Transactions (Right)
        split_box = tk.Frame(self, bg=settings.THEME["BACKGROUND"], padx=20, pady=5)
        split_box.pack(fill=tk.BOTH, expand=True)

        # Left: Incoming Orders from Pharmacist
        left_col = tk.Frame(
            split_box,
            bg=settings.THEME["SURFACE"],
            highlightbackground=settings.THEME["BORDER_LIGHT"],
            highlightthickness=1,
            padx=12,
            pady=10
        )
        left_col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))

        l_hdr = tk.Frame(left_col, bg=settings.THEME["SURFACE"])
        l_hdr.pack(fill=tk.X, pady=(0, 6))
        tk.Label(
            l_hdr,
            text="📋 Incoming Orders from Pharmacist (Pending Payment)",
            font=(settings.THEME["FONT_FAMILY"], 10, "bold"),
            fg=settings.THEME["PRIMARY"],
            bg=settings.THEME["SURFACE"]
        ).pack(side=tk.LEFT)

        tk.Button(
            l_hdr,
            text="🛒 Process Selected in POS",
            font=(settings.THEME["FONT_FAMILY"], 8, "bold"),
            bg=settings.THEME["SUCCESS"],
            fg=settings.THEME["TEXT_LIGHT"],
            relief=tk.FLAT,
            cursor="hand2",
            padx=10,
            pady=3,
            command=lambda: self._cashier_process_order(ord_tree)
        ).pack(side=tk.RIGHT)

        l_grid = tk.Frame(left_col, bg=settings.THEME["SURFACE"])
        l_grid.pack(fill=tk.BOTH, expand=True)
        l_grid.grid_rowconfigure(0, weight=1)
        l_grid.grid_columnconfigure(0, weight=1)

        o_cols = ("id", "order_no", "patient", "items", "total", "pharmacist", "time")
        ord_tree = ttk.Treeview(l_grid, columns=o_cols, show="headings", selectmode="browse")
        ord_tree.heading("id", text="ID")
        ord_tree.heading("order_no", text="Order #")
        ord_tree.heading("patient", text="Patient")
        ord_tree.heading("items", text="Items")
        ord_tree.heading("total", text="Est. Total")
        ord_tree.heading("pharmacist", text="Assigned By")
        ord_tree.heading("time", text="Time")

        ord_tree.column("id", width=35, minwidth=30, anchor="center")
        ord_tree.column("order_no", width=135, minwidth=115)
        ord_tree.column("patient", width=130, minwidth=100)
        ord_tree.column("items", width=70, minwidth=60, anchor="center")
        ord_tree.column("total", width=85, minwidth=75, anchor="e")
        ord_tree.column("pharmacist", width=105, minwidth=85)
        ord_tree.column("time", width=120, minwidth=100, anchor="center")

        oy = ttk.Scrollbar(l_grid, orient=tk.VERTICAL, command=ord_tree.yview)
        ox = ttk.Scrollbar(l_grid, orient=tk.HORIZONTAL, command=ord_tree.xview)
        ord_tree.configure(xscrollcommand=ox.set, yscrollcommand=oy.set)
        ord_tree.grid(row=0, column=0, sticky="nsew")
        oy.grid(row=0, column=1, sticky="ns")
        ox.grid(row=1, column=0, sticky="ew")
        ord_tree.bind("<Double-1>", lambda _: self._cashier_process_order(ord_tree))

        for po in pending_orders:
            ord_tree.insert(
                "",
                tk.END,
                values=(
                    po["id"],
                    po["order_number"],
                    po["patient_name"],
                    f"{po['item_count']} ({po['total_units']}u)",
                    format_currency(po["estimated_total"]),
                    po.get("pharmacist_name") or "Pharmacist",
                    str(po.get("created_at", ""))[:16]
                )
            )

        # Right: Recent Medicine Bills
        right_col = tk.Frame(
            split_box,
            bg=settings.THEME["SURFACE"],
            highlightbackground=settings.THEME["BORDER_LIGHT"],
            highlightthickness=1,
            padx=12,
            pady=10
        )
        right_col.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(8, 0))

        r_hdr = tk.Frame(right_col, bg=settings.THEME["SURFACE"])
        r_hdr.pack(fill=tk.X, pady=(0, 6))
        tk.Label(
            r_hdr,
            text="🧾 Recent Medicine Transactions (Double-click for Bill)",
            font=(settings.THEME["FONT_FAMILY"], 10, "bold"),
            fg=settings.THEME["TEXT_MAIN"],
            bg=settings.THEME["SURFACE"]
        ).pack(side=tk.LEFT)

        r_grid = tk.Frame(right_col, bg=settings.THEME["SURFACE"])
        r_grid.pack(fill=tk.BOTH, expand=True)
        r_grid.grid_rowconfigure(0, weight=1)
        r_grid.grid_columnconfigure(0, weight=1)

        s_cols = ("invoice", "customer", "amount", "payment", "timestamp")
        s_tree = ttk.Treeview(r_grid, columns=s_cols, show="headings", selectmode="browse")
        s_tree.heading("invoice", text="Invoice #")
        s_tree.heading("customer", text="Patient / Customer")
        s_tree.heading("amount", text="Grand Total")
        s_tree.heading("payment", text="Payment")
        s_tree.heading("timestamp", text="Time")

        s_tree.column("invoice", width=155, minwidth=130)
        s_tree.column("customer", width=150, minwidth=120)
        s_tree.column("amount", width=95, minwidth=80, anchor="e")
        s_tree.column("payment", width=80, minwidth=70, anchor="center")
        s_tree.column("timestamp", width=130, minwidth=110, anchor="center")

        sy = ttk.Scrollbar(r_grid, orient=tk.VERTICAL, command=s_tree.yview)
        sx = ttk.Scrollbar(r_grid, orient=tk.HORIZONTAL, command=s_tree.xview)
        s_tree.configure(xscrollcommand=sx.set, yscrollcommand=sy.set)
        s_tree.grid(row=0, column=0, sticky="nsew")
        sy.grid(row=0, column=1, sticky="ns")
        sx.grid(row=1, column=0, sticky="ew")
        s_tree.bind("<Double-1>", lambda _: self._open_receipt_from_tree(s_tree))

        for s in sales_service.get_recent_sales(limit=25):
            s_tree.insert(
                "",
                tk.END,
                values=(
                    s["invoice_number"],
                    s.get("customer_name") or "Walk-in Customer",
                    format_currency(s["grand_total"]),
                    s.get("payment_method") or "Cash",
                    str(s.get("sale_date", ""))[:19]
                )
            )

    def _cashier_process_order(self, ord_tree: ttk.Treeview) -> None:
        sel = ord_tree.selection()
        if not sel:
            messagebox.showwarning("Select Order", "Please select a Pending Pharmacist order to process in POS.")
            return
        order_id = int(ord_tree.item(sel[0], "values")[0])
        self.shell.show_billing(order_id=order_id)

    def _open_receipt_from_tree(self, tree: ttk.Treeview) -> None:
        sel = tree.selection()
        if not sel:
            return
        inv = tree.item(sel[0], "values")[0]
        sale_data = sales_service.get_sale_by_invoice(inv)
        if sale_data:
            from pharmacy_management.ui.billing import ReceiptModal
            ReceiptModal(self, sale_summary=sale_data, items=sale_data.get("items", []))

    # =========================================================================
    # 2. PHARMACIST ROLE DASHBOARD ("Availability & Assign to Cashier Focus")
    # =========================================================================
    def _init_pharmacist_dashboard(self) -> None:
        """Constructs clinical availability & patient assignment dashboard for Pharmacists."""
        top_bar = tk.Frame(self, bg=settings.THEME["BACKGROUND"], padx=20, pady=12)
        top_bar.pack(fill=tk.X)

        header_box = tk.Frame(top_bar, bg=settings.THEME["BACKGROUND"])
        header_box.pack(side=tk.LEFT)

        tk.Label(
            header_box,
            text="🩺 Pharmacist Clinical Availability & Patient Order Dashboard",
            font=(settings.THEME["FONT_FAMILY"], 15, "bold"),
            fg=settings.THEME["PRIMARY"],
            bg=settings.THEME["BACKGROUND"]
        ).pack(anchor="w")

        today_str = datetime.now().strftime("%A, %d %B %Y")
        tk.Label(
            header_box,
            text=f"Pharmacist: {self.shell.user.full_name} | Check Medicine Availability & Order to Cashier | {today_str}",
            font=(settings.THEME["FONT_FAMILY"], 9),
            fg=settings.THEME["TEXT_MUTED"],
            bg=settings.THEME["BACKGROUND"]
        ).pack(anchor="w")

        inv_summary = inventory_service.get_inventory_summary()
        all_orders = order_service.get_orders(limit=50)
        pending_count = sum(1 for o in all_orders if o["status"] == "Pending")

        cards_frame = tk.Frame(self, bg=settings.THEME["BACKGROUND"], padx=20, pady=5)
        cards_frame.pack(fill=tk.X)

        self._create_kpi_card(
            cards_frame,
            title="AVAILABLE MEDICINES",
            value=f"{inv_summary['total_medicines']} SKUs",
            subtitle=f"{inv_summary['total_units']} units in depot",
            color=settings.THEME["PRIMARY"]
        )
        self._create_kpi_card(
            cards_frame,
            title="ORDERS PENDING AT CASHIER",
            value=f"{pending_count} Orders",
            subtitle="Assigned & awaiting billing",
            color=settings.THEME["SECONDARY"]
        )
        self._create_kpi_card(
            cards_frame,
            title="LOW STOCK ALERTS",
            value=f"{inv_summary['low_stock_count']} Items",
            subtitle="Below safety reorder threshold",
            color=settings.THEME["WARNING"]
        )
        self._create_kpi_card(
            cards_frame,
            title="EXPIRED QUARANTINE",
            value=f"{inv_summary['expired_count']} Batches",
            subtitle="Blocked from patient assignment",
            color=settings.THEME["DANGER"]
        )

        # Quick Actions Bar (No POS Checkout for Pharmacist!)
        actions_bar = tk.Frame(self, bg=settings.THEME["BACKGROUND"], padx=20, pady=10)
        actions_bar.pack(fill=tk.X)

        tk.Button(
            actions_bar,
            text="🩺 Assign Medicines & Order to Cashier",
            font=(settings.THEME["FONT_FAMILY"], 10, "bold"),
            bg=settings.THEME["PRIMARY"],
            fg=settings.THEME["TEXT_LIGHT"],
            relief=tk.FLAT,
            cursor="hand2",
            padx=14,
            pady=7,
            command=self.shell.show_assign_medicines
        ).pack(side=tk.LEFT, padx=(0, 8))

        tk.Button(
            actions_bar,
            text="💊 Check Catalog Availability",
            font=(settings.THEME["FONT_FAMILY"], 9),
            bg=settings.THEME["SURFACE"],
            fg=settings.THEME["TEXT_MAIN"],
            relief=tk.SOLID,
            bd=1,
            cursor="hand2",
            padx=12,
            pady=6,
            command=self.shell.show_medicines
        ).pack(side=tk.LEFT, padx=(0, 8))

        tk.Button(
            actions_bar,
            text="⚠️ Expiry & Quarantine",
            font=(settings.THEME["FONT_FAMILY"], 9),
            bg=settings.THEME["SURFACE"],
            fg=settings.THEME["DANGER"],
            relief=tk.SOLID,
            bd=1,
            cursor="hand2",
            padx=12,
            pady=6,
            command=self.shell.show_inventory
        ).pack(side=tk.LEFT, padx=(0, 8))

        tk.Button(
            actions_bar,
            text="🚚 Restock Purchase",
            font=(settings.THEME["FONT_FAMILY"], 9),
            bg=settings.THEME["SURFACE"],
            fg=settings.THEME["TEXT_MAIN"],
            relief=tk.SOLID,
            bd=1,
            cursor="hand2",
            padx=12,
            pady=6,
            command=self.shell.show_purchases
        ).pack(side=tk.LEFT)

        # Split Body: Medicine Availability & Alerts (Left) + Orders Sent to Cashier (Right)
        bottom_area = tk.Frame(self, bg=settings.THEME["BACKGROUND"], padx=20, pady=5)
        bottom_area.pack(fill=tk.BOTH, expand=True)

        left_col = tk.Frame(
            bottom_area,
            bg=settings.THEME["SURFACE"],
            highlightbackground=settings.THEME["BORDER_LIGHT"],
            highlightthickness=1,
            padx=12,
            pady=10
        )
        left_col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 8))

        tk.Label(
            left_col,
            text="⚠️ Clinical Availability & Low Stock Alerts",
            font=(settings.THEME["FONT_FAMILY"], 10, "bold"),
            fg=settings.THEME["DANGER"],
            bg=settings.THEME["SURFACE"]
        ).pack(anchor="w", pady=(0, 6))

        l_grid = tk.Frame(left_col, bg=settings.THEME["SURFACE"])
        l_grid.pack(fill=tk.BOTH, expand=True)
        l_grid.grid_rowconfigure(0, weight=1)
        l_grid.grid_columnconfigure(0, weight=1)

        l_cols = ("name", "batch", "stock", "expiry", "status")
        l_tree = ttk.Treeview(l_grid, columns=l_cols, show="headings", height=8, selectmode="browse")
        l_tree.heading("name", text="Medicine / SKU")
        l_tree.heading("batch", text="Batch #")
        l_tree.heading("stock", text="Available")
        l_tree.heading("expiry", text="Expiry")
        l_tree.heading("status", text="Alert Status")

        l_tree.column("name", width=180, minwidth=140)
        l_tree.column("batch", width=95, minwidth=80, anchor="center")
        l_tree.column("stock", width=75, minwidth=60, anchor="center")
        l_tree.column("expiry", width=85, minwidth=80, anchor="center")
        l_tree.column("status", width=110, minwidth=90, anchor="center")

        l_yscroll = ttk.Scrollbar(l_grid, orient=tk.VERTICAL, command=l_tree.yview)
        l_xscroll = ttk.Scrollbar(l_grid, orient=tk.HORIZONTAL, command=l_tree.xview)
        l_tree.configure(xscrollcommand=l_xscroll.set, yscrollcommand=l_yscroll.set)
        l_tree.grid(row=0, column=0, sticky="nsew")
        l_yscroll.grid(row=0, column=1, sticky="ns")
        l_xscroll.grid(row=1, column=0, sticky="ew")

        for item in inventory_service.get_low_stock_items()[:20]:
            l_tree.insert(
                "",
                tk.END,
                values=(
                    item.name,
                    item.batch_number,
                    f"{item.stock_quantity} units",
                    item.expiry_date,
                    "EXPIRED" if item.is_expired else f"Low ({item.stock_quantity})"
                )
            )

        right_col = tk.Frame(
            bottom_area,
            bg=settings.THEME["SURFACE"],
            highlightbackground=settings.THEME["BORDER_LIGHT"],
            highlightthickness=1,
            padx=12,
            pady=10
        )
        right_col.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(8, 0))

        tk.Label(
            right_col,
            text="📤 Patient Orders Dispatched to Cashier",
            font=(settings.THEME["FONT_FAMILY"], 10, "bold"),
            fg=settings.THEME["PRIMARY"],
            bg=settings.THEME["SURFACE"]
        ).pack(anchor="w", pady=(0, 6))

        r_grid = tk.Frame(right_col, bg=settings.THEME["SURFACE"])
        r_grid.pack(fill=tk.BOTH, expand=True)
        r_grid.grid_rowconfigure(0, weight=1)
        r_grid.grid_columnconfigure(0, weight=1)

        r_cols = ("order_no", "patient", "items", "total", "status", "time")
        r_tree = ttk.Treeview(r_grid, columns=r_cols, show="headings", height=8, selectmode="browse")
        r_tree.heading("order_no", text="Order #")
        r_tree.heading("patient", text="Patient")
        r_tree.heading("items", text="Items")
        r_tree.heading("total", text="Est. Total")
        r_tree.heading("status", text="Status")
        r_tree.heading("time", text="Dispatched")

        r_tree.column("order_no", width=135, minwidth=115)
        r_tree.column("patient", width=130, minwidth=100)
        r_tree.column("items", width=70, minwidth=55, anchor="center")
        r_tree.column("total", width=85, minwidth=75, anchor="e")
        r_tree.column("status", width=85, minwidth=75, anchor="center")
        r_tree.column("time", width=120, minwidth=100, anchor="center")

        r_yscroll = ttk.Scrollbar(r_grid, orient=tk.VERTICAL, command=r_tree.yview)
        r_xscroll = ttk.Scrollbar(r_grid, orient=tk.HORIZONTAL, command=r_tree.xview)
        r_tree.configure(xscrollcommand=r_xscroll.set, yscrollcommand=r_yscroll.set)
        r_tree.grid(row=0, column=0, sticky="nsew")
        r_yscroll.grid(row=0, column=1, sticky="ns")
        r_xscroll.grid(row=1, column=0, sticky="ew")

        for o in all_orders[:25]:
            r_tree.insert(
                "",
                tk.END,
                values=(
                    o["order_number"],
                    o["patient_name"],
                    f"{o['item_count']} ({o['total_units']}u)",
                    format_currency(o["estimated_total"]),
                    o["status"],
                    str(o.get("created_at", ""))[:16]
                )
            )

    # =========================================================================
    # 3. ADMINISTRATOR EXECUTIVE DASHBOARD
    #    (Login/Logout Activity + Daily Stock Purchased & Sold + Bill History)
    # =========================================================================
    def _init_admin_dashboard(self) -> None:
        """Constructs executive oversight dashboard for Administrators."""
        top_bar = tk.Frame(self, bg=settings.THEME["BACKGROUND"], padx=20, pady=12)
        top_bar.pack(fill=tk.X)

        header_box = tk.Frame(top_bar, bg=settings.THEME["BACKGROUND"])
        header_box.pack(side=tk.LEFT)

        tk.Label(
            header_box,
            text="🛡️ Executive Enterprise Operations & Oversight Dashboard",
            font=(settings.THEME["FONT_FAMILY"], 15, "bold"),
            fg=settings.THEME["PRIMARY"],
            bg=settings.THEME["BACKGROUND"]
        ).pack(anchor="w")

        today_str = datetime.now().strftime("%A, %d %B %Y")
        tk.Label(
            header_box,
            text=f"Administrator: {self.shell.user.full_name} | Auth Activity, Stock Movement & Bill History | {today_str}",
            font=(settings.THEME["FONT_FAMILY"], 9),
            fg=settings.THEME["TEXT_MUTED"],
            bg=settings.THEME["BACKGROUND"]
        ).pack(anchor="w")

        today_iso = date.today().isoformat()
        daily_stock = report_service.get_daily_stock_movement(today_iso)
        auth_logs = report_service.get_auth_activity_logs("ALL", limit=150)
        users_list = auth_service.get_all_users()
        active_users = sum(1 for u in users_list if u.is_active)

        cards_frame = tk.Frame(self, bg=settings.THEME["BACKGROUND"], padx=20, pady=5)
        cards_frame.pack(fill=tk.X)

        self._create_kpi_card(
            cards_frame,
            title="TODAY'S TRANSACTIONS",
            value=f"{daily_stock['transaction_count']} Bills ({format_currency(daily_stock['total_sales_value'])})",
            subtitle="Total counter transactions today",
            color=settings.THEME["PRIMARY"]
        )
        self._create_kpi_card(
            cards_frame,
            title="STOCK SOLD TODAY",
            value=f"{daily_stock['total_units_sold']} Units",
            subtitle=f"Revenue: {format_currency(daily_stock['total_sales_value'])}",
            color=settings.THEME["SECONDARY"]
        )
        self._create_kpi_card(
            cards_frame,
            title="STOCK PURCHASED TODAY",
            value=f"{daily_stock['total_units_purchased']} Units",
            subtitle=f"{daily_stock['purchase_count']} POs | {format_currency(daily_stock['total_purchase_value'])}",
            color=settings.THEME["SUCCESS"]
        )
        self._create_kpi_card(
            cards_frame,
            title="AUTH LOGS & STAFF",
            value=f"{len(auth_logs)} Events",
            subtitle=f"{active_users} active staff accounts",
            color=settings.THEME["WARNING"]
        )

        # Quick Actions Bar
        actions_bar = tk.Frame(self, bg=settings.THEME["BACKGROUND"], padx=20, pady=8)
        actions_bar.pack(fill=tk.X)

        tk.Button(
            actions_bar,
            text="🧾 Open Full History View",
            font=(settings.THEME["FONT_FAMILY"], 9, "bold"),
            bg=settings.THEME["PRIMARY"],
            fg=settings.THEME["TEXT_LIGHT"],
            relief=tk.FLAT,
            cursor="hand2",
            padx=12,
            pady=5,
            command=self.shell.show_transaction_history
        ).pack(side=tk.LEFT, padx=(0, 8))

        tk.Button(
            actions_bar,
            text="📈 Business Reports",
            font=(settings.THEME["FONT_FAMILY"], 9),
            bg=settings.THEME["SURFACE"],
            fg=settings.THEME["TEXT_MAIN"],
            relief=tk.SOLID,
            bd=1,
            cursor="hand2",
            padx=12,
            pady=5,
            command=self.shell.show_reports
        ).pack(side=tk.LEFT, padx=(0, 8))

        tk.Button(
            actions_bar,
            text="👤 User Accounts",
            font=(settings.THEME["FONT_FAMILY"], 9),
            bg=settings.THEME["SURFACE"],
            fg=settings.THEME["TEXT_MAIN"],
            relief=tk.SOLID,
            bd=1,
            cursor="hand2",
            padx=12,
            pady=5,
            command=self.shell.show_users
        ).pack(side=tk.LEFT)

        # Executive Oversight Notebook Tabs
        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True, padx=20, pady=(4, 15))

        # TAB 1: Transaction History & Fetch Previous Bills
        tab_history = tk.Frame(notebook, bg=settings.THEME["BACKGROUND"])
        notebook.add(tab_history, text="  🧾 Transaction History & Previous Bills  ")
        from pharmacy_management.ui.transaction_history import TransactionHistoryPanel
        TransactionHistoryPanel(tab_history, user=self.shell.user, show_header=False)

        # TAB 2: Login / Logout & Security Activity Logs
        tab_auth = tk.Frame(notebook, bg=settings.THEME["BACKGROUND"], padx=10, pady=10)
        notebook.add(tab_auth, text="  🔐 Staff Login / Logout Activity  ")
        self._build_admin_auth_tab(tab_auth)

        # TAB 3: Daily Stock Purchased & Sold Ledger
        tab_stock = tk.Frame(notebook, bg=settings.THEME["BACKGROUND"], padx=10, pady=10)
        notebook.add(tab_stock, text="  📦 Daily Stock Purchased & Sold  ")
        self._build_admin_stock_tab(tab_stock, today_iso)

    def _build_admin_auth_tab(self, parent: tk.Frame) -> None:
        """Builds searchable Login/Logout activity ledger for Admin oversight."""
        ctrl = tk.Frame(parent, bg=settings.THEME["SURFACE"], padx=12, pady=8)
        ctrl.pack(fill=tk.X, pady=(0, 8))

        tk.Label(ctrl, text="Filter Auth Activity:", font=(settings.THEME["FONT_FAMILY"], 9, "bold"), bg=settings.THEME["SURFACE"]).pack(side=tk.LEFT, padx=(0, 8))
        combo_auth = ttk.Combobox(ctrl, state="readonly", values=["ALL", "LOGIN", "LOGOUT", "FAILED"], width=16)
        combo_auth.pack(side=tk.LEFT, padx=(0, 10))
        combo_auth.current(0)

        grid_card = tk.Frame(parent, bg=settings.THEME["SURFACE"], padx=10, pady=10)
        grid_card.pack(fill=tk.BOTH, expand=True)
        grid_card.grid_rowconfigure(0, weight=1)
        grid_card.grid_columnconfigure(0, weight=1)

        cols = ("timestamp", "username", "full_name", "role", "action", "details")
        tree = ttk.Treeview(grid_card, columns=cols, show="headings", selectmode="browse")
        tree.heading("timestamp", text="Date & Time")
        tree.heading("username", text="Username")
        tree.heading("full_name", text="Staff Name")
        tree.heading("role", text="Role")
        tree.heading("action", text="Event")
        tree.heading("details", text="Session / Security Details")

        tree.column("timestamp", width=145, minwidth=125, anchor="center")
        tree.column("username", width=110, minwidth=90)
        tree.column("full_name", width=150, minwidth=120)
        tree.column("role", width=95, minwidth=80, anchor="center")
        tree.column("action", width=130, minwidth=105, anchor="center")
        tree.column("details", width=360, minwidth=220)

        y_sc = ttk.Scrollbar(grid_card, orient=tk.VERTICAL, command=tree.yview)
        x_sc = ttk.Scrollbar(grid_card, orient=tk.HORIZONTAL, command=tree.xview)
        tree.configure(xscrollcommand=x_sc.set, yscrollcommand=y_sc.set)
        tree.grid(row=0, column=0, sticky="nsew")
        y_sc.grid(row=0, column=1, sticky="ns")
        x_sc.grid(row=1, column=0, sticky="ew")

        def refresh_auth() -> None:
            for itm in tree.get_children():
                tree.delete(itm)
            rows = report_service.get_auth_activity_logs(filter_type=combo_auth.get(), limit=150)
            for r in rows:
                tree.insert(
                    "",
                    tk.END,
                    values=(
                        str(r.get("timestamp", ""))[:19],
                        r.get("username", ""),
                        r.get("full_name", "-"),
                        r.get("role", "-"),
                        r.get("action", ""),
                        r.get("details", "")
                    )
                )

        combo_auth.bind("<<ComboboxSelected>>", lambda _: refresh_auth())
        tk.Button(
            ctrl,
            text="🔄 Refresh Logs",
            font=(settings.THEME["FONT_FAMILY"], 8, "bold"),
            bg=settings.THEME["PRIMARY"],
            fg=settings.THEME["TEXT_LIGHT"],
            relief=tk.FLAT,
            cursor="hand2",
            padx=10,
            pady=3,
            command=refresh_auth
        ).pack(side=tk.LEFT)

        refresh_auth()

    def _build_admin_stock_tab(self, parent: tk.Frame, default_date: str) -> None:
        """Builds daily Stock Purchased & Stock Sold inspection tab."""
        ctrl = tk.Frame(parent, bg=settings.THEME["SURFACE"], padx=12, pady=8)
        ctrl.pack(fill=tk.X, pady=(0, 8))

        tk.Label(ctrl, text="Date (YYYY-MM-DD):", font=(settings.THEME["FONT_FAMILY"], 9, "bold"), bg=settings.THEME["SURFACE"]).pack(side=tk.LEFT, padx=(0, 6))
        ent_date = ttk.Entry(ctrl, width=14)
        ent_date.pack(side=tk.LEFT, padx=(0, 8))
        ent_date.insert(0, default_date)

        lbl_day_totals = tk.Label(ctrl, text="", font=(settings.THEME["FONT_FAMILY"], 9, "bold"), fg=settings.THEME["PRIMARY"], bg=settings.THEME["SURFACE"])
        lbl_day_totals.pack(side=tk.RIGHT)

        split = tk.Frame(parent, bg=settings.THEME["BACKGROUND"])
        split.pack(fill=tk.BOTH, expand=True)

        # Left: Stock Purchased
        p_card = tk.Frame(split, bg=settings.THEME["SURFACE"], padx=10, pady=8)
        p_card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 6))
        tk.Label(p_card, text="🚚 Stock Purchased (Inbound)", font=(settings.THEME["FONT_FAMILY"], 10, "bold"), fg=settings.THEME["SUCCESS"], bg=settings.THEME["SURFACE"]).pack(anchor="w", pady=(0, 5))

        p_grid = tk.Frame(p_card, bg=settings.THEME["SURFACE"])
        p_grid.pack(fill=tk.BOTH, expand=True)
        p_grid.grid_rowconfigure(0, weight=1)
        p_grid.grid_columnconfigure(0, weight=1)

        p_cols = ("po", "med", "batch", "qty", "amt", "supplier", "time")
        p_tree = ttk.Treeview(p_grid, columns=p_cols, show="headings")
        p_tree.heading("po", text="PO #")
        p_tree.heading("med", text="Medicine")
        p_tree.heading("batch", text="Batch")
        p_tree.heading("qty", text="Qty In")
        p_tree.heading("amt", text="Cost")
        p_tree.heading("supplier", text="Supplier")
        p_tree.heading("time", text="Time")

        p_tree.column("po", width=115, minwidth=95)
        p_tree.column("med", width=140, minwidth=110)
        p_tree.column("batch", width=85, minwidth=70, anchor="center")
        p_tree.column("qty", width=60, minwidth=50, anchor="center")
        p_tree.column("amt", width=80, minwidth=70, anchor="e")
        p_tree.column("supplier", width=125, minwidth=100)
        p_tree.column("time", width=115, minwidth=95, anchor="center")

        py = ttk.Scrollbar(p_grid, orient=tk.VERTICAL, command=p_tree.yview)
        px = ttk.Scrollbar(p_grid, orient=tk.HORIZONTAL, command=p_tree.xview)
        p_tree.configure(xscrollcommand=px.set, yscrollcommand=py.set)
        p_tree.grid(row=0, column=0, sticky="nsew")
        py.grid(row=0, column=1, sticky="ns")
        px.grid(row=1, column=0, sticky="ew")

        # Right: Stock Sold
        s_card = tk.Frame(split, bg=settings.THEME["SURFACE"], padx=10, pady=8)
        s_card.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(6, 0))
        tk.Label(s_card, text="🛒 Stock Sold (Outbound)", font=(settings.THEME["FONT_FAMILY"], 10, "bold"), fg=settings.THEME["SECONDARY"], bg=settings.THEME["SURFACE"]).pack(anchor="w", pady=(0, 5))

        s_grid = tk.Frame(s_card, bg=settings.THEME["SURFACE"])
        s_grid.pack(fill=tk.BOTH, expand=True)
        s_grid.grid_rowconfigure(0, weight=1)
        s_grid.grid_columnconfigure(0, weight=1)

        s_cols = ("inv", "med", "batch", "qty", "amt", "staff", "time")
        s_tree = ttk.Treeview(s_grid, columns=s_cols, show="headings")
        s_tree.heading("inv", text="Invoice #")
        s_tree.heading("med", text="Medicine")
        s_tree.heading("batch", text="Batch")
        s_tree.heading("qty", text="Qty Out")
        s_tree.heading("amt", text="Total")
        s_tree.heading("staff", text="Served By")
        s_tree.heading("time", text="Time")

        s_tree.column("inv", width=125, minwidth=105)
        s_tree.column("med", width=140, minwidth=110)
        s_tree.column("batch", width=85, minwidth=70, anchor="center")
        s_tree.column("qty", width=60, minwidth=50, anchor="center")
        s_tree.column("amt", width=80, minwidth=70, anchor="e")
        s_tree.column("staff", width=110, minwidth=90)
        s_tree.column("time", width=115, minwidth=95, anchor="center")

        sy = ttk.Scrollbar(s_grid, orient=tk.VERTICAL, command=s_tree.yview)
        sx = ttk.Scrollbar(s_grid, orient=tk.HORIZONTAL, command=s_tree.xview)
        s_tree.configure(xscrollcommand=sx.set, yscrollcommand=sy.set)
        s_tree.grid(row=0, column=0, sticky="nsew")
        sy.grid(row=0, column=1, sticky="ns")
        sx.grid(row=1, column=0, sticky="ew")

        def load_stock_day() -> None:
            for itm in p_tree.get_children():
                p_tree.delete(itm)
            for itm in s_tree.get_children():
                s_tree.delete(itm)

            day_val = ent_date.get().strip() or default_date
            data = report_service.get_daily_stock_movement(day_val)
            lbl_day_totals.config(
                text=(
                    f"Purchased: {data['total_units_purchased']} units ({format_currency(data['total_purchase_value'])})  |  "
                    f"Sold: {data['total_units_sold']} units ({format_currency(data['total_sales_value'])})"
                )
            )
            for pr in data["purchased_items"]:
                p_tree.insert("", tk.END, values=(
                    pr["ref_number"], pr["medicine_name"], pr["batch_number"],
                    pr["quantity"], format_currency(pr["amount"]),
                    pr.get("supplier_name") or "-", str(pr.get("timestamp", ""))[:16]
                ))
            for sr in data["sold_items"]:
                s_tree.insert("", tk.END, values=(
                    sr["ref_number"], sr["medicine_name"], sr["batch_number"],
                    sr["quantity"], format_currency(sr["amount"]),
                    sr.get("operator_name") or "Cashier", str(sr.get("timestamp", ""))[:16]
                ))

        tk.Button(
            ctrl,
            text="Load Date",
            font=(settings.THEME["FONT_FAMILY"], 8, "bold"),
            bg=settings.THEME["PRIMARY"],
            fg=settings.THEME["TEXT_LIGHT"],
            relief=tk.FLAT,
            cursor="hand2",
            padx=10,
            pady=3,
            command=load_stock_day
        ).pack(side=tk.LEFT)

        load_stock_day()

    # =========================================================================
    # REUSABLE KPI CARD HELPER
    # =========================================================================
    def _create_kpi_card(
        self,
        parent: tk.Widget,
        title: str,
        value: str,
        subtitle: str,
        color: str
    ) -> None:
        """Helper generating stylized metric summary card."""
        card = tk.Frame(
            parent,
            bg=settings.THEME["SURFACE"],
            highlightbackground=settings.THEME["BORDER_LIGHT"],
            highlightthickness=1,
            padx=14,
            pady=10
        )
        card.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=4)

        tk.Label(
            card,
            text=title,
            font=(settings.THEME["FONT_FAMILY"], 8, "bold"),
            fg=color,
            bg=settings.THEME["SURFACE"]
        ).pack(anchor="w")

        tk.Label(
            card,
            text=value,
            font=(settings.THEME["FONT_FAMILY"], 14, "bold"),
            fg=settings.THEME["TEXT_MAIN"],
            bg=settings.THEME["SURFACE"]
        ).pack(anchor="w", pady=(2, 0))

        tk.Label(
            card,
            text=subtitle,
            font=(settings.THEME["FONT_FAMILY"], 8),
            fg=settings.THEME["TEXT_MUTED"],
            bg=settings.THEME["SURFACE"]
        ).pack(anchor="w", pady=(2, 0))
