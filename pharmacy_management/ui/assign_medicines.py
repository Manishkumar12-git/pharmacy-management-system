"""
================================================================================
Pharmacy Management System - Pharmacist Patient Assignment & Order Queue View
================================================================================
Module: pharmacy_management.ui.assign_medicines
Quality Objective: Q10 - Improve Documentation & Clinical Role Separation

Description:
    Dedicated Pharmacist interface to verify live medicine availability/expiry,
    assign medicines to a patient, and dispatch the order to the Cashier counter
    for final billing & payment processing. Zero direct SQL in UI.
================================================================================
"""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import List, Dict, Any, Optional
from pharmacy_management.config import settings
from pharmacy_management.services.search_service import search_service
from pharmacy_management.services.sales_service import sales_service
from pharmacy_management.services.order_service import order_service
from pharmacy_management.models.user import User
from pharmacy_management.models.medicine import Medicine
from pharmacy_management.utils.helpers import format_currency, get_expiry_status


class AssignMedicinesView(ttk.Frame):
    """Pharmacist view for checking stock availability and ordering medicines to Cashier."""

    def __init__(self, parent: tk.Widget, user: User):
        """Initializes Pharmacist patient assignment view."""
        super().__init__(parent)
        self.user = user
        self.pack(fill=tk.BOTH, expand=True)

        self.order_items: List[Dict[str, Any]] = []
        self.selected_medicine: Optional[Medicine] = None
        self.search_results: List[Medicine] = []
        self.customer_map: Dict[str, Optional[int]] = {}

        self._init_ui()
        self._load_customers()
        self._load_orders_queue()

    def _init_ui(self) -> None:
        """Constructs split Pharmacist workflow: Availability Check + Order Builder on Left, Queue on Right."""
        top_bar = tk.Frame(self, bg=settings.THEME["BACKGROUND"], padx=20, pady=12)
        top_bar.pack(fill=tk.X)

        title_box = tk.Frame(top_bar, bg=settings.THEME["BACKGROUND"])
        title_box.pack(side=tk.LEFT)

        tk.Label(
            title_box,
            text="🩺 Assign Medicines & Send Order to Cashier",
            font=(settings.THEME["FONT_FAMILY"], 15, "bold"),
            fg=settings.THEME["PRIMARY"],
            bg=settings.THEME["BACKGROUND"]
        ).pack(anchor="w")

        tk.Label(
            title_box,
            text="Verify real-time stock & expiry safety, assign patient medicines, and dispatch order to Cashier counter",
            font=(settings.THEME["FONT_FAMILY"], 9),
            fg=settings.THEME["TEXT_MUTED"],
            bg=settings.THEME["BACKGROUND"]
        ).pack(anchor="w")

        workspace = tk.Frame(self, bg=settings.THEME["BACKGROUND"], padx=20, pady=5)
        workspace.pack(fill=tk.BOTH, expand=True)

        # LEFT: Patient Selection, Availability Check, Order List
        left_box = tk.Frame(workspace, bg=settings.THEME["BACKGROUND"])
        left_box.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 12))

        entry_card = tk.Frame(
            left_box,
            bg=settings.THEME["SURFACE"],
            highlightbackground=settings.THEME["BORDER_LIGHT"],
            highlightthickness=1,
            padx=14,
            pady=12
        )
        entry_card.pack(fill=tk.X, pady=(0, 10))

        # Patient / Customer Row
        pat_row = tk.Frame(entry_card, bg=settings.THEME["SURFACE"])
        pat_row.pack(fill=tk.X, pady=(0, 8))

        tk.Label(pat_row, text="Registered Patient:", font=(settings.THEME["FONT_FAMILY"], 9, "bold"), bg=settings.THEME["SURFACE"]).pack(side=tk.LEFT, padx=(0, 6))
        self.combo_customer = ttk.Combobox(pat_row, state="readonly", width=26)
        self.combo_customer.pack(side=tk.LEFT, padx=(0, 8))
        self.combo_customer.bind("<<ComboboxSelected>>", lambda _: self._on_customer_picked())

        tk.Button(
            pat_row,
            text="➕ Register Patient",
            font=(settings.THEME["FONT_FAMILY"], 8),
            bg=settings.THEME["SURFACE_ALT"],
            cursor="hand2",
            command=self._open_new_customer_dialog
        ).pack(side=tk.LEFT, padx=(0, 10))

        tk.Label(pat_row, text="Patient Full Name (First & Last) *:", font=(settings.THEME["FONT_FAMILY"], 9, "bold"), bg=settings.THEME["SURFACE"]).pack(side=tk.LEFT, padx=(0, 5))
        self.ent_patient_name = ttk.Entry(pat_row, width=22)
        self.ent_patient_name.pack(side=tk.LEFT)

        # Availability Check Search Row
        med_row = tk.Frame(entry_card, bg=settings.THEME["SURFACE"])
        med_row.pack(fill=tk.X, pady=(0, 6))

        tk.Label(med_row, text="Check Availability (Drug / Barcode):", font=(settings.THEME["FONT_FAMILY"], 9, "bold"), bg=settings.THEME["SURFACE"]).pack(side=tk.LEFT, padx=(0, 6))
        self.ent_med_search = ttk.Entry(med_row, width=28)
        self.ent_med_search.pack(side=tk.LEFT, padx=(0, 10))
        self.ent_med_search.bind("<KeyRelease>", lambda _: self._on_med_search_typing())

        tk.Label(med_row, text="Qty:", font=(settings.THEME["FONT_FAMILY"], 9, "bold"), bg=settings.THEME["SURFACE"]).pack(side=tk.LEFT, padx=(0, 5))
        self.ent_qty = ttk.Entry(med_row, width=6)
        self.ent_qty.pack(side=tk.LEFT, padx=(0, 10))
        self.ent_qty.insert(0, "1")

        tk.Button(
            med_row,
            text="➕ Add to Order",
            font=(settings.THEME["FONT_FAMILY"], 9, "bold"),
            bg=settings.THEME["PRIMARY"],
            fg=settings.THEME["TEXT_LIGHT"],
            relief=tk.FLAT,
            cursor="hand2",
            padx=12,
            pady=3,
            command=self._handle_add_item
        ).pack(side=tk.LEFT)

        self.listbox_meds = tk.Listbox(entry_card, height=5, font=(settings.THEME["FONT_FAMILY"], 9))
        self.listbox_meds.pack(fill=tk.X, pady=(4, 6))
        self.listbox_meds.bind("<<ListboxSelect>>", self._on_med_selected)

        self.lbl_avail_status = tk.Label(
            entry_card,
            text="Type medicine name or barcode above to inspect stock availability & expiry status.",
            font=(settings.THEME["FONT_FAMILY"], 8, "bold"),
            fg=settings.THEME["TEXT_MUTED"],
            bg=settings.THEME["SURFACE"]
        )
        self.lbl_avail_status.pack(anchor="w")

        # Assigned Medicines Table
        cart_card = tk.Frame(
            left_box,
            bg=settings.THEME["SURFACE"],
            highlightbackground=settings.THEME["BORDER_LIGHT"],
            highlightthickness=1,
            padx=14,
            pady=10
        )
        cart_card.pack(fill=tk.BOTH, expand=True)

        hdr_row = tk.Frame(cart_card, bg=settings.THEME["SURFACE"])
        hdr_row.pack(fill=tk.X, pady=(0, 6))
        tk.Label(hdr_row, text="Assigned Medicines for Patient Order", font=(settings.THEME["FONT_FAMILY"], 10, "bold"), bg=settings.THEME["SURFACE"]).pack(side=tk.LEFT)
        tk.Button(
            hdr_row,
            text="Remove Item",
            font=(settings.THEME["FONT_FAMILY"], 8),
            fg=settings.THEME["DANGER"],
            bg=settings.THEME["SURFACE_ALT"],
            relief=tk.FLAT,
            cursor="hand2",
            command=self._handle_remove_item
        ).pack(side=tk.RIGHT)

        grid_box = tk.Frame(cart_card, bg=settings.THEME["SURFACE"])
        grid_box.pack(fill=tk.BOTH, expand=True)
        grid_box.grid_rowconfigure(0, weight=1)
        grid_box.grid_columnconfigure(0, weight=1)

        cols = ("idx", "name", "batch", "qty", "price", "total", "expiry")
        self.order_tree = ttk.Treeview(grid_box, columns=cols, show="headings", height=6, selectmode="browse")
        self.order_tree.heading("idx", text="#")
        self.order_tree.heading("name", text="Medicine Name")
        self.order_tree.heading("batch", text="Batch #")
        self.order_tree.heading("qty", text="Qty")
        self.order_tree.heading("price", text="Unit Price")
        self.order_tree.heading("total", text="Subtotal")
        self.order_tree.heading("expiry", text="Expiry")

        self.order_tree.column("idx", width=35, minwidth=30, anchor="center")
        self.order_tree.column("name", width=190, minwidth=150)
        self.order_tree.column("batch", width=95, minwidth=80, anchor="center")
        self.order_tree.column("qty", width=50, minwidth=45, anchor="center")
        self.order_tree.column("price", width=80, minwidth=70, anchor="e")
        self.order_tree.column("total", width=85, minwidth=75, anchor="e")
        self.order_tree.column("expiry", width=90, minwidth=80, anchor="center")

        y_sc = ttk.Scrollbar(grid_box, orient=tk.VERTICAL, command=self.order_tree.yview)
        x_sc = ttk.Scrollbar(grid_box, orient=tk.HORIZONTAL, command=self.order_tree.xview)
        self.order_tree.configure(xscrollcommand=x_sc.set, yscrollcommand=y_sc.set)
        self.order_tree.grid(row=0, column=0, sticky="nsew")
        y_sc.grid(row=0, column=1, sticky="ns")
        x_sc.grid(row=1, column=0, sticky="ew")

        # Notes & Send to Cashier Footer
        send_row = tk.Frame(cart_card, bg=settings.THEME["SURFACE"])
        send_row.pack(fill=tk.X, pady=(8, 0))

        tk.Label(send_row, text="Dosage / Notes:", font=(settings.THEME["FONT_FAMILY"], 8, "bold"), bg=settings.THEME["SURFACE"]).pack(side=tk.LEFT, padx=(0, 5))
        self.ent_notes = ttk.Entry(send_row, width=32)
        self.ent_notes.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))

        self.lbl_est_total = tk.Label(send_row, text="Est: Rs.0.00", font=(settings.THEME["FONT_FAMILY"], 10, "bold"), fg=settings.THEME["PRIMARY"], bg=settings.THEME["SURFACE"])
        self.lbl_est_total.pack(side=tk.LEFT, padx=(0, 10))

        tk.Button(
            send_row,
            text="📤 Send Order to Cashier",
            font=(settings.THEME["FONT_FAMILY"], 10, "bold"),
            bg=settings.THEME["SUCCESS"],
            fg=settings.THEME["TEXT_LIGHT"],
            relief=tk.FLAT,
            cursor="hand2",
            padx=14,
            pady=6,
            command=self._handle_send_order
        ).pack(side=tk.RIGHT)

        # RIGHT: Live Queue of Orders Sent to Cashier
        right_box = tk.Frame(
            workspace,
            bg=settings.THEME["SURFACE"],
            highlightbackground=settings.THEME["BORDER_LIGHT"],
            highlightthickness=1,
            padx=14,
            pady=12,
            width=410
        )
        right_box.pack(side=tk.RIGHT, fill=tk.BOTH)
        right_box.pack_propagate(False)

        q_hdr = tk.Frame(right_box, bg=settings.THEME["SURFACE"])
        q_hdr.pack(fill=tk.X, pady=(0, 8))
        tk.Label(q_hdr, text="📋 Orders Dispatched to Cashier", font=(settings.THEME["FONT_FAMILY"], 11, "bold"), fg=settings.THEME["TEXT_MAIN"], bg=settings.THEME["SURFACE"]).pack(side=tk.LEFT)
        tk.Button(q_hdr, text="🔄", font=(settings.THEME["FONT_FAMILY"], 8), command=self._load_orders_queue).pack(side=tk.RIGHT)

        q_filter_row = tk.Frame(right_box, bg=settings.THEME["SURFACE"])
        q_filter_row.pack(fill=tk.X, pady=(0, 8))
        tk.Label(q_filter_row, text="Status:", font=(settings.THEME["FONT_FAMILY"], 8, "bold"), bg=settings.THEME["SURFACE"]).pack(side=tk.LEFT, padx=(0, 5))
        self.combo_status_filter = ttk.Combobox(q_filter_row, state="readonly", values=["All", "Pending", "Completed", "Cancelled"], width=14)
        self.combo_status_filter.pack(side=tk.LEFT)
        self.combo_status_filter.current(0)
        self.combo_status_filter.bind("<<ComboboxSelected>>", lambda _: self._load_orders_queue())

        tk.Button(
            q_filter_row,
            text="Cancel Pending",
            font=(settings.THEME["FONT_FAMILY"], 8),
            fg=settings.THEME["DANGER"],
            bg=settings.THEME["SURFACE_ALT"],
            relief=tk.FLAT,
            cursor="hand2",
            command=self._handle_cancel_order
        ).pack(side=tk.RIGHT)

        q_grid = tk.Frame(right_box, bg=settings.THEME["SURFACE"])
        q_grid.pack(fill=tk.BOTH, expand=True)
        q_grid.grid_rowconfigure(0, weight=1)
        q_grid.grid_columnconfigure(0, weight=1)

        q_cols = ("id", "order_no", "patient", "items", "total", "status", "time")
        self.queue_tree = ttk.Treeview(q_grid, columns=q_cols, show="headings", selectmode="browse")
        self.queue_tree.heading("id", text="ID")
        self.queue_tree.heading("order_no", text="Order #")
        self.queue_tree.heading("patient", text="Patient")
        self.queue_tree.heading("items", text="Items")
        self.queue_tree.heading("total", text="Est. Total")
        self.queue_tree.heading("status", text="Status")
        self.queue_tree.heading("time", text="Created")

        self.queue_tree.column("id", width=35, minwidth=30, anchor="center")
        self.queue_tree.column("order_no", width=135, minwidth=115)
        self.queue_tree.column("patient", width=120, minwidth=95)
        self.queue_tree.column("items", width=45, minwidth=40, anchor="center")
        self.queue_tree.column("total", width=80, minwidth=70, anchor="e")
        self.queue_tree.column("status", width=80, minwidth=70, anchor="center")
        self.queue_tree.column("time", width=125, minwidth=105, anchor="center")

        qy = ttk.Scrollbar(q_grid, orient=tk.VERTICAL, command=self.queue_tree.yview)
        qx = ttk.Scrollbar(q_grid, orient=tk.HORIZONTAL, command=self.queue_tree.xview)
        self.queue_tree.configure(xscrollcommand=qx.set, yscrollcommand=qy.set)
        self.queue_tree.grid(row=0, column=0, sticky="nsew")
        qy.grid(row=0, column=1, sticky="ns")
        qx.grid(row=1, column=0, sticky="ew")

    def _load_customers(self) -> None:
        customers = search_service.search_customers("")
        self.customer_map = {"-- Enter New Patient Name --": None}
        names = ["-- Enter New Patient Name --"]
        for c in customers:
            lbl = f"{c['name']} ({c['phone']})"
            names.append(lbl)
            self.customer_map[lbl] = c["id"]
        self.combo_customer["values"] = names
        self.combo_customer.current(0)

    def _on_customer_picked(self) -> None:
        sel = self.combo_customer.get()
        self.ent_patient_name.delete(0, tk.END)
        if sel and not sel.startswith("--"):
            clean_name = sel.split(" (")[0] if " (" in sel else sel
            self.ent_patient_name.insert(0, clean_name)

    def _open_new_customer_dialog(self) -> None:
        from pharmacy_management.ui.customers import CustomerDialog
        CustomerDialog(self, title="Register Patient / Customer", on_saved=self._load_customers)

    def _on_med_search_typing(self) -> None:
        q = self.ent_med_search.get().strip()
        self.listbox_meds.delete(0, tk.END)
        self.search_results = search_service.search_medicines(q, active_only=True)[:10] if q else []
        for m in self.search_results:
            avail_tag = "EXPIRED" if m.is_expired else ("OUT OF STOCK" if m.stock_quantity <= 0 else f"Avail: {m.stock_quantity}")
            self.listbox_meds.insert(
                tk.END,
                f"{m.name} | {avail_tag} | Batch: {m.batch_number} | Exp: {m.expiry_date} | {format_currency(m.unit_price)}"
            )

    def _on_med_selected(self, event: Any) -> None:
        sel = self.listbox_meds.curselection()
        if not sel or sel[0] >= len(self.search_results):
            return
        m = self.search_results[sel[0]]
        self.selected_medicine = m
        status_text, fg_col, _ = get_expiry_status(m.expiry_date)
        stock_note = "OUT OF STOCK" if m.stock_quantity <= 0 else f"{m.stock_quantity} units available"
        rx_tag = " | Rx Required" if m.prescription_required else ""
        self.lbl_avail_status.config(
            text=f"{m.name}: {stock_note} | Expiry: {m.expiry_date} ({status_text}){rx_tag}",
            fg=settings.THEME["DANGER"] if (m.is_expired or m.stock_quantity <= 0) else fg_col
        )

    def _handle_add_item(self) -> None:
        if not self.selected_medicine:
            messagebox.showwarning("Select Medicine", "Please search and select a medicine to check availability first.")
            return

        qty_str = self.ent_qty.get().strip()
        if not qty_str.isdigit() or int(qty_str) <= 0:
            messagebox.showerror("Invalid Quantity", "Please enter a positive integer quantity.")
            return
        qty = int(qty_str)

        # Poka-Yoke availability & expiry check
        for existing in self.order_items:
            if existing["medicine_id"] == self.selected_medicine.id:
                new_qty = existing["quantity"] + qty
                ok, err, _ = sales_service.validate_cart_item(self.selected_medicine.id, new_qty)
                if not ok:
                    messagebox.showerror("Availability / Safety Block", err)
                    return
                existing["quantity"] = new_qty
                existing["total"] = round(new_qty * existing["unit_price"], 2)
                self._refresh_order_tree()
                return

        ok, err, _ = sales_service.validate_cart_item(self.selected_medicine.id, qty)
        if not ok:
            messagebox.showerror("Availability / Safety Block", err)
            return

        self.order_items.append({
            "medicine_id": self.selected_medicine.id,
            "name": self.selected_medicine.name,
            "batch_number": self.selected_medicine.batch_number,
            "unit_price": self.selected_medicine.unit_price,
            "quantity": qty,
            "total": round(qty * self.selected_medicine.unit_price, 2),
            "expiry_date": self.selected_medicine.expiry_date,
        })
        self._refresh_order_tree()

    def _refresh_order_tree(self) -> None:
        for itm in self.order_tree.get_children():
            self.order_tree.delete(itm)
        est = 0.0
        for idx, item in enumerate(self.order_items, 1):
            est += item["total"]
            self.order_tree.insert(
                "",
                tk.END,
                values=(
                    idx,
                    item["name"],
                    item["batch_number"],
                    item["quantity"],
                    format_currency(item["unit_price"]),
                    format_currency(item["total"]),
                    item["expiry_date"]
                )
            )
        self.lbl_est_total.config(text=f"Est: {format_currency(est)}")

    def _handle_remove_item(self) -> None:
        sel = self.order_tree.selection()
        if not sel:
            return
        idx = self.order_tree.index(sel[0])
        del self.order_items[idx]
        self._refresh_order_tree()

    def _handle_send_order(self) -> None:
        if not self.order_items:
            messagebox.showwarning("Empty Order", "Please add available medicines before sending to Cashier.")
            return

        cust_sel = self.combo_customer.get()
        cust_id = self.customer_map.get(cust_sel)
        pat_name = self.ent_patient_name.get().strip()
        notes = self.ent_notes.get().strip()

        ok, msg, _ = order_service.create_patient_order(
            pharmacist_id=self.user.id,
            patient_name=pat_name,
            items=self.order_items,
            customer_id=cust_id,
            notes=notes
        )
        if ok:
            messagebox.showinfo("Dispatched to Cashier", msg)
            self.order_items.clear()
            self._refresh_order_tree()
            self.ent_notes.delete(0, tk.END)
            self._load_orders_queue()
        else:
            messagebox.showerror("Order Error", msg)

    def _load_orders_queue(self) -> None:
        for itm in self.queue_tree.get_children():
            self.queue_tree.delete(itm)
        status_f = self.combo_status_filter.get()
        orders = order_service.get_orders(status=status_f, limit=80)
        for o in orders:
            self.queue_tree.insert(
                "",
                tk.END,
                values=(
                    o["id"],
                    o["order_number"],
                    o["patient_name"],
                    f"{o['item_count']} ({o['total_units']}u)",
                    format_currency(o["estimated_total"]),
                    o["status"],
                    str(o.get("created_at", ""))[:16]
                )
            )

    def _handle_cancel_order(self) -> None:
        sel = self.queue_tree.selection()
        if not sel:
            messagebox.showwarning("Selection Required", "Please select a Pending order to cancel.")
            return
        order_id = int(self.queue_tree.item(sel[0], "values")[0])
        ok, msg = order_service.cancel_order(order_id, self.user.id)
        if ok:
            messagebox.showinfo("Cancelled", msg)
            self._load_orders_queue()
        else:
            messagebox.showerror("Cannot Cancel", msg)
