"""
================================================================================
Pharmacy Management System - Universal Search Service
================================================================================
Module: pharmacy_management.services.search_service
Quality Objective: Q10 - Improve Documentation & Rapid Data Retrieval

Description:
    Provides indexed and multi-attribute search across the pharmaceutical
    catalog, customer registry, supplier listings, and sales invoices.
================================================================================
"""

import re
from typing import List, Dict, Any, Optional, Tuple
from pharmacy_management.database.db import db_manager
from pharmacy_management.models.medicine import Medicine
from pharmacy_management.utils.validators import (
    validate_customer_name, validate_customer_phone, validate_email
)
from pharmacy_management.utils.logger import get_logger

logger = get_logger(__name__)


class SearchService:
    """Consolidated search facility across entities."""

    def search_medicines(self, query: str, active_only: bool = True) -> List[Medicine]:
        """Searches medicines by name, generic name, barcode, batch number, or manufacturer.

        Args:
            query (str): Search keyword.
            active_only (bool): If True, limits results to Active items.

        Returns:
            List[Medicine]: Matching medicine entities.
        """
        if not query or not query.strip():
            sql = """
                SELECT m.*, c.name AS category_name
                FROM medicines m
                LEFT JOIN categories c ON m.category_id = c.id
                WHERE 1=1
            """
            if active_only:
                sql += " AND m.status = 'Active'"
            sql += " ORDER BY m.name ASC LIMIT 100"
            rows = db_manager.fetch_all(sql)
            return [Medicine.from_row(r) for r in rows]

        pattern = f"%{query.strip()}%"
        sql = """
            SELECT m.*, c.name AS category_name
            FROM medicines m
            LEFT JOIN categories c ON m.category_id = c.id
            WHERE (
                m.name LIKE ?
                OR m.generic_name LIKE ?
                OR m.barcode LIKE ?
                OR m.batch_number LIKE ?
                OR m.manufacturer LIKE ?
            )
        """
        if active_only:
            sql += " AND m.status = 'Active'"

        sql += " ORDER BY m.name ASC LIMIT 100"
        rows = db_manager.fetch_all(sql, (pattern, pattern, pattern, pattern, pattern))
        return [Medicine.from_row(r) for r in rows]

    def search_sales(self, query: str) -> List[Dict[str, Any]]:
        """Searches sales records by invoice number, customer phone, customer name, or payment method."""
        if not query or not query.strip():
            sql = """
                SELECT s.*, c.name AS customer_name, u.full_name AS cashier_name
                FROM sales s
                LEFT JOIN customers c ON s.customer_id = c.id
                LEFT JOIN users u ON s.user_id = u.id
                ORDER BY s.sale_date DESC LIMIT 50
            """
            return db_manager.fetch_all(sql)

        pattern = f"%{query.strip()}%"
        sql = """
            SELECT s.*, c.name AS customer_name, u.full_name AS cashier_name
            FROM sales s
            LEFT JOIN customers c ON s.customer_id = c.id
            LEFT JOIN users u ON s.user_id = u.id
            WHERE s.invoice_number LIKE ?
               OR c.name LIKE ?
               OR c.phone LIKE ?
               OR s.payment_method LIKE ?
            ORDER BY s.sale_date DESC LIMIT 50
        """
        return db_manager.fetch_all(sql, (pattern, pattern, pattern, pattern))

    def search_customers(self, query: str) -> List[Dict[str, Any]]:
        """Searches customers by name or phone."""
        if not query or not query.strip():
            return db_manager.fetch_all("SELECT * FROM customers ORDER BY name ASC LIMIT 50")

        pattern = f"%{query.strip()}%"
        sql = """
            SELECT * FROM customers
            WHERE name LIKE ? OR phone LIKE ?
            ORDER BY name ASC LIMIT 50
        """
        return db_manager.fetch_all(sql, (pattern, pattern))

    def search_suppliers(self, query: str) -> List[Dict[str, Any]]:
        """Searches suppliers by company name, contact person, or telephone."""
        if not query or not query.strip():
            return db_manager.fetch_all("SELECT * FROM suppliers ORDER BY name ASC LIMIT 50")

        pattern = f"%{query.strip()}%"
        sql = """
            SELECT * FROM suppliers
            WHERE name LIKE ? OR contact_person LIKE ? OR phone LIKE ?
            ORDER BY name ASC LIMIT 50
        """
        return db_manager.fetch_all(sql, (pattern, pattern, pattern))

    def register_customer(
        self,
        name: str,
        phone: str,
        email: Optional[str] = None,
        address: Optional[str] = None,
        user_id: Optional[int] = None
    ) -> Tuple[bool, str, Optional[int]]:
        """Validates and registers a new retail customer with Poka-Yoke safeguards."""
        val_n = validate_customer_name(name)
        if not val_n:
            self._log_poka_yoke(val_n.error_code or "ERR_INVALID_NAME", str(name), val_n.message, user_id)
            return False, val_n.message, None

        val_p = validate_customer_phone(phone)
        if not val_p:
            self._log_poka_yoke(val_p.error_code or "ERR_INVALID_PHONE", str(phone), val_p.message, user_id)
            return False, val_p.message, None

        raw_email = (email or "").strip()
        if raw_email:
            val_e = validate_email(raw_email)
            if not val_e:
                return False, val_e.message, None

        clean_name = " ".join(name.strip().split()).title()
        digits = re.sub(r"[\s\-\(\)\+]", "", phone.strip())
        if len(digits) == 12 and digits.startswith("91"):
            clean_phone = digits[2:]
        elif len(digits) == 11 and digits.startswith("0"):
            clean_phone = digits[1:]
        else:
            clean_phone = digits

        existing = db_manager.fetch_one("SELECT id FROM customers WHERE phone = ?", (clean_phone,))
        if existing:
            return False, f"A customer with phone '{clean_phone}' is already registered.", None

        try:
            cust_id = db_manager.execute_query(
                "INSERT INTO customers (name, phone, email, address) VALUES (?, ?, ?, ?)",
                (clean_name, clean_phone, raw_email or None, (address or "").strip() or None)
            )
            logger.info("Registered customer '%s' (ID: %s)", clean_name, cust_id)
            return True, f"Customer '{clean_name}' registered successfully.", cust_id
        except Exception as exc:
            logger.error("Customer registration failed: %s", exc)
            return False, f"Database error registering customer: {str(exc)}", None

    def _log_poka_yoke(self, rule_name: str, attempted: str, msg: str, user_id: Optional[int] = None) -> None:
        """Logs Poka-Yoke validation interceptions for FMEA/Pareto telemetry."""
        try:
            db_manager.execute_query(
                """
                INSERT INTO poka_yoke_events (user_id, rule_name, attempted_value, message, status)
                VALUES (?, ?, ?, ?, 'PREVENTED')
                """,
                (user_id, rule_name, attempted, msg)
            )
        except Exception as exc:
            logger.debug("Poka-Yoke event log skipped: %s", exc)


# Global singleton instance
search_service = SearchService()

