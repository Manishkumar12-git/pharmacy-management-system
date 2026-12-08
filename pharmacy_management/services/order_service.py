"""
================================================================================
Pharmacy Management System - Pharmacist-to-Cashier Patient Order Service
================================================================================
Module: pharmacy_management.services.order_service
Quality Objective: Q10 - Improve Documentation & Clinical Role Separation

Description:
    Governs the clinical handoff workflow between Pharmacist and Cashier:
      1. Pharmacist verifies medicine availability/expiry and assigns medicines
         to a patient, creating a Pending order queued for the Cashier.
      2. Cashier retrieves Pending orders at the POS counter, processes billing
         checkout via SalesService, and marks the order Completed.
================================================================================
"""

from datetime import datetime
import random
from typing import List, Dict, Any, Optional, Tuple
from pharmacy_management.database.db import db_manager
from pharmacy_management.services.sales_service import sales_service
from pharmacy_management.utils.validators import validate_customer_name
from pharmacy_management.utils.logger import get_logger

logger = get_logger(__name__)


def _generate_order_number() -> str:
    """Generates a unique sequential-timestamped order number (ORD-YYYYMMDD-HHMMSS-XXX)."""
    now = datetime.now()
    rand = random.randint(100, 999)
    return f"ORD-{now.strftime('%Y%m%d-%H%M%S')}-{rand}"


class OrderService:
    """Service governing Pharmacist medicine assignments and Cashier checkout queue."""

    def create_patient_order(
        self,
        pharmacist_id: int,
        patient_name: str,
        items: List[Dict[str, Any]],
        customer_id: Optional[int] = None,
        notes: Optional[str] = None
    ) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """Creates a Pending patient medicine order sent to the Cashier counter."""
        if not items:
            return False, "Order list is empty. Please add at least one available medicine.", None

        val_p = validate_customer_name(patient_name)
        if not val_p:
            return False, val_p.message, None
        clean_patient = " ".join(str(patient_name).strip().split()).title()

        # Validate every medicine availability and expiration via SalesService Poka-Yoke gate
        verified_items: List[Dict[str, Any]] = []
        estimated_total = 0.0
        for item in items:
            mid = int(item["medicine_id"])
            qty = int(item.get("quantity", 1))
            ok, msg, med_dict = sales_service.validate_cart_item(mid, qty)
            if not ok or not med_dict:
                return False, f"Cannot assign medicine: {msg}", None

            unit_price = float(med_dict["unit_price"])
            line_total = round(unit_price * qty, 2)
            estimated_total += line_total
            verified_items.append({
                "medicine_id": mid,
                "medicine_name": med_dict["name"],
                "batch_number": med_dict["batch_number"],
                "expiry_date": med_dict["expiry_date"],
                "quantity": qty,
                "unit_price": unit_price,
                "total_price": line_total,
            })

        order_number = _generate_order_number()
        conn = db_manager.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO prescription_orders (
                    order_number, patient_name, customer_id, pharmacist_id, status, notes
                ) VALUES (?, ?, ?, ?, 'Pending', ?)
                """,
                (order_number, clean_patient, customer_id, pharmacist_id, (notes or "").strip() or None)
            )
            order_id = cursor.lastrowid

            for v_item in verified_items:
                cursor.execute(
                    """
                    INSERT INTO prescription_order_items (
                        order_id, medicine_id, quantity, unit_price, total_price
                    ) VALUES (?, ?, ?, ?, ?)
                    """,
                    (order_id, v_item["medicine_id"], v_item["quantity"], v_item["unit_price"], v_item["total_price"])
                )

            cursor.execute(
                """
                INSERT INTO audit_logs (user_id, username, action, entity_type, entity_id, details)
                VALUES (
                    ?,
                    (SELECT username FROM users WHERE id = ?),
                    'ASSIGN_ORDER',
                    'prescription_orders',
                    ?,
                    ?
                )
                """,
                (
                    pharmacist_id,
                    pharmacist_id,
                    order_id,
                    f"Order {order_number} assigned for '{clean_patient}' ({len(verified_items)} items, Est. Rs.{estimated_total:.2f})"
                )
            )

            conn.commit()
            cursor.close()
            logger.info("Pharmacist order %s created for patient '%s'", order_number, clean_patient)
            return True, f"Order {order_number} sent to Cashier counter.", {
                "id": order_id,
                "order_number": order_number,
                "patient_name": clean_patient,
                "estimated_total": round(estimated_total, 2),
                "items": verified_items,
            }
        except Exception as exc:
            conn.rollback()
            logger.error("Failed to create patient order: %s", exc)
            return False, f"Database error creating order: {str(exc)}", None

    def get_orders(
        self,
        status: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Retrieves patient orders assigned by Pharmacist with item count and estimated totals."""
        sql = """
            SELECT
                o.*,
                u_ph.full_name AS pharmacist_name,
                u_ca.full_name AS cashier_name,
                COALESCE(c.phone, '-') AS customer_phone,
                COUNT(oi.id) AS item_count,
                COALESCE(SUM(oi.quantity), 0) AS total_units,
                COALESCE(SUM(oi.total_price), 0.0) AS estimated_total
            FROM prescription_orders o
            LEFT JOIN users u_ph ON o.pharmacist_id = u_ph.id
            LEFT JOIN users u_ca ON o.cashier_id = u_ca.id
            LEFT JOIN customers c ON o.customer_id = c.id
            LEFT JOIN prescription_order_items oi ON oi.order_id = o.id
            WHERE 1=1
        """
        params: List[Any] = []
        if status and status != "All":
            sql += " AND o.status = ?"
            params.append(status)

        sql += " GROUP BY o.id ORDER BY o.created_at DESC LIMIT ?"
        params.append(limit)
        return db_manager.fetch_all(sql, tuple(params))

    def get_order_details(self, order_id: int) -> Optional[Dict[str, Any]]:
        """Retrieves full header and line items (with live stock/expiry) for an order."""
        header = db_manager.fetch_one(
            """
            SELECT o.*, u_ph.full_name AS pharmacist_name, c.name AS customer_name, c.phone AS customer_phone
            FROM prescription_orders o
            LEFT JOIN users u_ph ON o.pharmacist_id = u_ph.id
            LEFT JOIN customers c ON o.customer_id = c.id
            WHERE o.id = ?
            """,
            (order_id,)
        )
        if not header:
            return None

        items = db_manager.fetch_all(
            """
            SELECT oi.*, m.name AS medicine_name, m.batch_number, m.expiry_date, m.stock_quantity AS live_stock
            FROM prescription_order_items oi
            JOIN medicines m ON oi.medicine_id = m.id
            WHERE oi.order_id = ?
            """,
            (order_id,)
        )
        data = dict(header)
        data["items"] = items
        return data

    def mark_order_completed(self, order_id: int, cashier_id: int, invoice_number: str) -> bool:
        """Marks a pending Pharmacist order as Completed once Cashier finalizes the bill."""
        try:
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            db_manager.execute_query(
                """
                UPDATE prescription_orders
                SET status = 'Completed', cashier_id = ?, sale_invoice_number = ?, completed_at = ?
                WHERE id = ? AND status = 'Pending'
                """,
                (cashier_id, invoice_number, now_str, order_id)
            )
            logger.info("Order ID %s marked Completed (Invoice %s)", order_id, invoice_number)
            return True
        except Exception as exc:
            logger.error("Failed to mark order %s completed: %s", order_id, exc)
            return False

    def cancel_order(self, order_id: int, user_id: int) -> Tuple[bool, str]:
        """Cancels a Pending order before checkout."""
        row = db_manager.fetch_one("SELECT order_number, status FROM prescription_orders WHERE id = ?", (order_id,))
        if not row:
            return False, "Order not found."
        if row["status"] != "Pending":
            return False, f"Cannot cancel order '{row['order_number']}' because its status is '{row['status']}'."

        db_manager.execute_query(
            "UPDATE prescription_orders SET status = 'Cancelled' WHERE id = ?",
            (order_id,)
        )
        return True, f"Order {row['order_number']} cancelled."


# Global singleton instance
order_service = OrderService()
