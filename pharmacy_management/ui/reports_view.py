"""
================================================================================
Pharmacy Management System - Executive Business Reports View
================================================================================
Module: pharmacy_management.ui.reports_view
Quality Objective: Q10 - Improve Documentation & Operational Visibility

Description:
    Provides Administrators with formatted Sales & Revenue, Inventory Asset
    Valuation, and Critical Expiry Risk & Quarantine reports with clipboard export.
    Zero direct SQL executed in UI.
================================================================================
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date
from pharmacy_management.config import settings
from pharmacy_management.models.user import User
from pharmacy_management.reports.sales_report import SalesReportGenerator
from pharmacy_management.reports.inventory_report import InventoryReportGenerator
from pharmacy_management.reports.expiry_report import ExpiryReportGenerator


class ReportsView(ttk.Frame):
    """Business reporting view for Sales, Inventory Valuation, and Expiry Risk."""

    def __init__(self, parent: tk.Widget, user: User):
        """Initializes business reports view."""
        super().__init__(parent)
        self.user = user
        self.pack(fill=tk.BOTH, expand=True)

        self._init_ui()
        self._load_report("sales")

    def _init_ui(self) -> None:
        top_bar = tk.Frame(self, bg=settings.THEME["BACKGROUND"], padx=20, pady=12)
        top_bar.pack(fill=tk.X)

        tk.Label(
            top_bar,
            text="📈 Executive Business & Stock Reports",
            font=(settings.THEME["FONT_FAMILY"], 15, "bold"),
            fg=settings.THEME["PRIMARY"],
            bg=settings.THEME["BACKGROUND"]
        ).pack(side=tk.LEFT)

        tk.Button(
            top_bar,
            text="📋 Copy Report Text",
            font=(settings.THEME["FONT_FAMILY"], 9, "bold"),
            bg=settings.THEME["SURFACE"],
            fg=settings.THEME["TEXT_MAIN"],
            relief=tk.SOLID,
            bd=1,
            cursor="hand2",
            padx=12,
            pady=4,
            command=self._copy_report
        ).pack(side=tk.RIGHT)

        # Controls Strip
        ctrl_bar = tk.Frame(
            self,
            bg=settings.THEME["SURFACE"],
            highlightbackground=settings.THEME["BORDER_LIGHT"],
            highlightthickness=1,
            padx=16,
            pady=10
        )
        ctrl_bar.pack(fill=tk.X, padx=20, pady=(0, 10))

        tk.Button(
            ctrl_bar,
            text="💰 Sales & Revenue Report",
            font=(settings.THEME["FONT_FAMILY"], 9, "bold"),
            bg=settings.THEME["PRIMARY"],
            fg=settings.THEME["TEXT_LIGHT"],
            relief=tk.FLAT,
            cursor="hand2",
            padx=12,
            pady=5,
            command=lambda: self._load_report("sales")
        ).pack(side=tk.LEFT, padx=(0, 8))

        tk.Button(
            ctrl_bar,
            text="📦 Inventory Valuation Report",
            font=(settings.THEME["FONT_FAMILY"], 9, "bold"),
            bg=settings.THEME["SECONDARY"],
            fg=settings.THEME["TEXT_LIGHT"],
            relief=tk.FLAT,
            cursor="hand2",
            padx=12,
            pady=5,
            command=lambda: self._load_report("inventory")
        ).pack(side=tk.LEFT, padx=(0, 8))

        tk.Button(
            ctrl_bar,
            text="⚠️ Expiry & Quarantine Report",
            font=(settings.THEME["FONT_FAMILY"], 9, "bold"),
            bg=settings.THEME["WARNING"],
            fg=settings.THEME["TEXT_LIGHT"],
            relief=tk.FLAT,
            cursor="hand2",
            padx=12,
            pady=5,
            command=lambda: self._load_report("expiry")
        ).pack(side=tk.LEFT, padx=(0, 16))

        tk.Label(ctrl_bar, text="Sales Date Filter:", font=(settings.THEME["FONT_FAMILY"], 8, "bold"), bg=settings.THEME["SURFACE"]).pack(side=tk.LEFT, padx=(0, 4))
        self.ent_from = ttk.Entry(ctrl_bar, width=11)
        self.ent_from.pack(side=tk.LEFT, padx=(0, 4))
        self.ent_to = ttk.Entry(ctrl_bar, width=11)
        self.ent_to.pack(side=tk.LEFT, padx=(0, 6))
        tk.Button(
            ctrl_bar,
            text="Today",
            font=(settings.THEME["FONT_FAMILY"], 8),
            bg=settings.THEME["SURFACE_ALT"],
            relief=tk.FLAT,
            cursor="hand2",
            command=self._apply_today_sales
        ).pack(side=tk.LEFT)

        # Scrollable Monospace Report Container
        body = tk.Frame(
            self,
            bg=settings.THEME["SURFACE"],
            highlightbackground=settings.THEME["BORDER_LIGHT"],
            highlightthickness=1,
            padx=12,
            pady=12
        )
        body.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 20))
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, weight=1)

        self.txt_report = tk.Text(
            body,
            font=(settings.THEME["FONT_FAMILY_MONO"], 10),
            bg="#ffffff",
            fg=settings.THEME["TEXT_MAIN"],
            wrap=tk.NONE,
            padx=16,
            pady=14
        )
        y_sc = ttk.Scrollbar(body, orient=tk.VERTICAL, command=self.txt_report.yview)
        x_sc = ttk.Scrollbar(body, orient=tk.HORIZONTAL, command=self.txt_report.xview)
        self.txt_report.configure(yscrollcommand=y_sc.set, xscrollcommand=x_sc.set)

        self.txt_report.grid(row=0, column=0, sticky="nsew")
        y_sc.grid(row=0, column=1, sticky="ns")
        x_sc.grid(row=1, column=0, sticky="ew")

    def _apply_today_sales(self) -> None:
        today_str = date.today().isoformat()
        self.ent_from.delete(0, tk.END)
        self.ent_from.insert(0, today_str)
        self.ent_to.delete(0, tk.END)
        self.ent_to.insert(0, today_str)
        self._load_report("sales")

    def _load_report(self, report_type: str) -> None:
        if report_type == "sales":
            start = self.ent_from.get().strip() or None
            end = self.ent_to.get().strip() or None
            content = SalesReportGenerator.generate_text_report(start_date=start, end_date=end)
        elif report_type == "inventory":
            content = InventoryReportGenerator.generate_text_report()
        else:
            content = ExpiryReportGenerator.generate_text_report()

        self.txt_report.configure(state="normal")
        self.txt_report.delete("1.0", tk.END)
        self.txt_report.insert("1.0", content)
        self.txt_report.configure(state="disabled")

    def _copy_report(self) -> None:
        content = self.txt_report.get("1.0", tk.END).strip()
        self.clipboard_clear()
        self.clipboard_append(content)
        messagebox.showinfo("Copied", "Report text copied to system clipboard.")
