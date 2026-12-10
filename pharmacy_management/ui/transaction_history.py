"""
================================================================================
Pharmacy Management System - Transaction History & Previous Bills Viewer
================================================================================
Module: pharmacy_management.ui.transaction_history
Quality Objective: Q10 - Improve Documentation & Audit Traceability

Description:
    Provides searchable historical billing records and lets Administrators or
    Cashiers fetch and view any previous itemized bill receipt in ReceiptModal.
    Zero direct SQL executed in UI.
================================================================================
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date
from typing import Optional, Any
from pharmacy_management.config import settings
from pharmacy_management.services.sales_service import sales_service
from pharmacy_management.models.user import User
from pharmacy_management.ui.billing import ReceiptModal
from pharmacy_management.utils.helpers import format_currency


class TransactionHistoryPanel(ttk.Frame):
    """Reusable searchable transaction history panel with previous bill fetching."""

    def __init__(self, parent: tk.Widget, user: User, show_header: bool = True):
        """Initializes transaction history panel."""
        super().__init__(parent)
        self.user = user
        self.show_header = show_header
        self.pack(fill=tk.BOTH, expand=True)

        self._init_ui()
        self.load_history()

    def _init_ui(self) -> None:
        if self.show_header:
            top_bar = tk.Frame(self, bg=settings.THEME["BACKGROUND"], padx=20, pady=12)
            top_bar.pack(fill=tk.X)

            tk.Label(
                top_bar,
                text="🧾 Transaction History & Previous Bills",
                font=(settings.THEME["FONT_FAMILY"], 15, "bold"),
                fg=settings.THEME["PRIMARY"],
                bg=settings.THEME["BACKGROUND"]
            ).pack(side=tk.LEFT)

            tk.Label(
                top_bar,
                text="Double-click any invoice or click 'Fetch Selected Bill' to view full itemized receipt",
                font=(settings.THEME["FONT_FAMILY"], 9),
                fg=settings.THEME["TEXT_MUTED"],
                bg=settings.THEME["BACKGROUND"]
            ).pack(side=tk.RIGHT)

        # Filter Strip
        filter_bar = tk.Frame(
            self,
            bg=settings.THEME["SURFACE"],
            highlightbackground=settings.THEME["BORDER_LIGHT"],
            highlightthickness=1,
            padx=14,
            pady=8
        )
        filter_bar.pack(fill=tk.X, padx=12 if not self.show_header else 20, pady=(6, 8))

        tk.Label(filter_bar, text="Search Bill / Customer / Staff:", font=(settings.THEME["FONT_FAMILY"], 9, "bold"), bg=settings.THEME["SURFACE"]).pack(side=tk.LEFT, padx=(0, 6))
        self.ent_query = ttk.Entry(filter_bar, width=26)
        self.ent_query.pack(side=tk.LEFT, padx=(0, 12))
        self.ent_query.bind("<Return>", lambda _: self.load_history())

        tk.Label(filter_bar, text="From (YYYY-MM-DD):", font=(settings.THEME["FONT_FAMILY"], 8, "bold"), bg=settings.THEME["SURFACE"]).pack(side=tk.LEFT, padx=(0, 4))
        self.ent_from = ttk.Entry(filter_bar, width=12)
        self.ent_from.pack(side=tk.LEFT, padx=(0, 10))

        tk.Label(filter_bar, text="To (YYYY-MM-DD):", font=(settings.THEME["FONT_FAMILY"], 8, "bold"), bg=settings.THEME["SURFACE"]).pack(side=tk.LEFT, padx=(0, 4))
        self.ent_to = ttk.Entry(filter_bar, width=12)
        self.ent_to.pack(side=tk.LEFT, padx=(0, 10))

        tk.Button(
            filter_bar,
            text="🔍 Fetch Bills",
            font=(settings.THEME["FONT_FAMILY"], 9, "bold"),
            bg=settings.THEME["PRIMARY"],
            fg=settings.THEME["TEXT_LIGHT"],
            relief=tk.FLAT,
            cursor="hand2",
            padx=10,
            pady=3,
            command=self.load_history
        ).pack(side=tk.LEFT, padx=(0, 6))

        tk.Button(
            filter_bar,
            text="Today",
            font=(settings.THEME["FONT_FAMILY"], 8),
            bg=settings.THEME["SURFACE_ALT"],
            relief=tk.FLAT,
            cursor="hand2",
            padx=8,
            pady=3,
            command=self._filter_today
        ).pack(side=tk.LEFT, padx=(0, 4))

        tk.Button(
            filter_bar,
            text="All History",
            font=(settings.THEME["FONT_FAMILY"], 8),
            bg=settings.THEME["SURFACE_ALT"],
            relief=tk.FLAT,
            cursor="hand2",
            padx=8,
            pady=3,
            command=self._filter_all
        ).pack(side=tk.LEFT, padx=(0, 8))

        tk.Button(
            filter_bar,
            text="🧾 Fetch Selected Bill",
            font=(settings.THEME["FONT_FAMILY"], 9, "bold"),
            bg=settings.THEME["SECONDARY"],
            fg=settings.THEME["TEXT_LIGHT"],
            relief=tk.FLAT,
            cursor="hand2",
            padx=12,
            pady=3,
            command=self._open_selected_bill
        ).pack(side=tk.RIGHT)

        # Table Container with Dual Scrollbars
        table_card = tk.Frame(
            self,
            bg=settings.THEME["SURFACE"],
            highlightbackground=settings.THEME["BORDER_LIGHT"],
            highlightthickness=1,
            padx=12,
            pady=10
        )
        table_card.pack(fill=tk.BOTH, expand=True, padx=12 if not self.show_header else 20, pady=(0, 12))
        table_card.grid_rowconfigure(0, weight=1)
        table_card.grid_columnconfigure(0, weight=1)

        cols = ("invoice", "date", "customer", "items", "subtotal", "discount", "tax", "total", "payment", "assigned_by", "served_by")
        self.tree = ttk.Treeview(table_card, columns=cols, show="headings", selectmode="browse")

        self.tree.heading("invoice", text="Invoice Number")
        self.tree.heading("date", text="Date & Time")
        self.tree.heading("customer", text="Patient / Customer")
        self.tree.heading("items", text="Items (Units)")
        self.tree.heading("subtotal", text="Subtotal")
        self.tree.heading("discount", text="Discount")
        self.tree.heading("tax", text="Tax")
        self.tree.heading("total", text="Grand Total")
        self.tree.heading("payment", text="Payment")
        self.tree.heading("assigned_by", text="Assigned By (DR)")
        self.tree.heading("served_by", text="Served By")

        self.tree.column("invoice", width=165, minwidth=140)
        self.tree.column("date", width=140, minwidth=120, anchor="center")
        self.tree.column("customer", width=160, minwidth=125)
        self.tree.column("items", width=95, minwidth=80, anchor="center")
        self.tree.column("subtotal", width=85, minwidth=75, anchor="e")
        self.tree.column("discount", width=80, minwidth=70, anchor="e")
        self.tree.column("tax", width=75, minwidth=65, anchor="e")
        self.tree.column("total", width=100, minwidth=85, anchor="e")
        self.tree.column("payment", width=85, minwidth=75, anchor="center")
        self.tree.column("assigned_by", width=135, minwidth=110)
        self.tree.column("served_by", width=155, minwidth=125)

        y_sc = ttk.Scrollbar(table_card, orient=tk.VERTICAL, command=self.tree.yview)
        x_sc = ttk.Scrollbar(table_card, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(xscrollcommand=x_sc.set, yscrollcommand=y_sc.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        y_sc.grid(row=0, column=1, sticky="ns")
        x_sc.grid(row=1, column=0, sticky="ew")

        self.tree.bind("<Double-1>", lambda _: self._open_selected_bill())

        self.lbl_summary = tk.Label(
            self,
            text="Showing 0 historical invoices.",
            font=(settings.THEME["FONT_FAMILY"], 8, "bold"),
            fg=settings.THEME["TEXT_MUTED"],
            bg=settings.THEME["BACKGROUND"]
        )
        self.lbl_summary.pack(anchor="w", padx=14 if not self.show_header else 22, pady=(0, 8))

    def _filter_today(self) -> None:
        today_str = date.today().isoformat()
        self.ent_from.delete(0, tk.END)
        self.ent_from.insert(0, today_str)
        self.ent_to.delete(0, tk.END)
        self.ent_to.insert(0, today_str)
        self.load_history()

    def _filter_all(self) -> None:
        self.ent_query.delete(0, tk.END)
        self.ent_from.delete(0, tk.END)
        self.ent_to.delete(0, tk.END)
        self.load_history()

    def load_history(self) -> None:
        """Queries SalesService for matching invoices and updates table."""
        for itm in self.tree.get_children():
            self.tree.delete(itm)

        rows = sales_service.search_sales_history(
            query=self.ent_query.get().strip(),
            start_date=self.ent_from.get().strip() or None,
            end_date=self.ent_to.get().strip() or None,
            limit=200
        )

        total_sum = 0.0
        for r in rows:
            total_sum += float(r.get("grand_total", 0.0))
            served = f"{r.get('issuer_name') or 'Staff'} ({r.get('issuer_role') or 'Staff'})"
            self.tree.insert(
                "",
                tk.END,
                values=(
                    r["invoice_number"],
                    str(r.get("sale_date", ""))[:19],
                    r.get("customer_name") or "Walk-in Customer",
                    f"{r.get('line_count', 0)} ({r.get('total_units', 0)}u)",
                    format_currency(r.get("subtotal", 0.0)),
                    format_currency(r.get("discount_amount", 0.0)),
                    format_currency(r.get("tax_amount", 0.0)),
                    format_currency(r.get("grand_total", 0.0)),
                    r.get("payment_method") or "Cash",
                    r.get("assigned_by") or "Direct OTC",
                    served
                )
            )
        self.lbl_summary.config(
            text=f"Fetched {len(rows)} invoice(s) | Cumulative Total: {format_currency(total_sum)} (Double-click any row to view bill receipt)"
        )

    def _open_selected_bill(self) -> None:
        """Fetches complete invoice & line items and opens ReceiptModal."""
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Selection Required", "Please select a bill/invoice from the transaction history table.")
            return
        invoice_num = self.tree.item(sel[0], "values")[0]
        sale_data = sales_service.get_sale_by_invoice(invoice_num)
        if not sale_data:
            messagebox.showerror("Not Found", f"Could not retrieve bill details for '{invoice_num}'.")
            return
        ReceiptModal(self, sale_summary=sale_data, items=sale_data.get("items", []))


class TransactionHistoryView(TransactionHistoryPanel):
    """Full-screen Transaction History view for Admin and Cashier navigation."""

    def __init__(self, parent: tk.Widget, user: User):
        super().__init__(parent, user=user, show_header=True)
