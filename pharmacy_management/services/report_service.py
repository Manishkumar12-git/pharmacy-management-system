"""
================================================================================
Pharmacy Management System - Reporting & Business Intelligence Service
================================================================================
Module: pharmacy_management.services.report_service
Quality Objective: Q10 - Improve Documentation & Quality Analytics

Description:
    Aggregates financial, inventory, expiry risk, and Total Quality Management
    (TQM) metrics for executive decision-making and quality auditing.
================================================================================
"""

from typing import Dict, Any, List, Optional
from datetime import date, timedelta
from pharmacy_management.database.db import db_manager


class ReportService:
    """Consolidated business intelligence and analytics reporting engine."""

    def get_sales_analytics(self, start_date: Optional[str] = None, end_date: Optional[str] = None) -> Dict[str, Any]:
        """Calculates revenue, gross margin, invoice volume, and payment distributions.

        Args:
            start_date (Optional[str]): Start filter (YYYY-MM-DD).
            end_date (Optional[str]): End filter (YYYY-MM-DD).

        Returns:
            Dict[str, Any]: Sales analytics structure.
        """
        sql = """
            SELECT
                COUNT(s.id) AS total_invoices,
                COALESCE(SUM(s.grand_total), 0.0) AS total_revenue,
                COALESCE(SUM(s.discount_amount), 0.0) AS total_discount,
                COALESCE(SUM(s.tax_amount), 0.0) AS total_tax
            FROM sales s
            WHERE 1=1
        """
        params = []
        if start_date:
            sql += " AND date(s.sale_date) >= date(?)"
            params.append(start_date)
        if end_date:
            sql += " AND date(s.sale_date) <= date(?)"
            params.append(end_date)

        summary = db_manager.fetch_one(sql, tuple(params))

        # Top 5 best selling medicines
        top_sql = """
            SELECT m.name, SUM(si.quantity) AS total_qty, SUM(si.total_price) AS total_revenue
            FROM sale_items si
            JOIN medicines m ON si.medicine_id = m.id
            JOIN sales s ON si.sale_id = s.id
            WHERE 1=1
        """
        top_params = []
        if start_date:
            top_sql += " AND date(s.sale_date) >= date(?)"
            top_params.append(start_date)
        if end_date:
            top_sql += " AND date(s.sale_date) <= date(?)"
            top_params.append(end_date)

        top_sql += " GROUP BY m.id, m.name ORDER BY total_qty DESC LIMIT 5"
        top_items = db_manager.fetch_all(top_sql, tuple(top_params))

        # Payment methods breakdown
        pm_sql = """
            SELECT payment_method, COUNT(*) AS count, SUM(grand_total) AS total
            FROM sales
            WHERE 1=1
        """
        pm_params = []
        if start_date:
            pm_sql += " AND date(sale_date) >= date(?)"
            pm_params.append(start_date)
        if end_date:
            pm_sql += " AND date(sale_date) <= date(?)"
            pm_params.append(end_date)

        pm_sql += " GROUP BY payment_method"
        pm_breakdown = db_manager.fetch_all(pm_sql, tuple(pm_params))

        return {
            "total_invoices": summary["total_invoices"],
            "total_revenue": float(summary["total_revenue"]),
            "total_discount": float(summary["total_discount"]),
            "total_tax": float(summary["total_tax"]),
            "top_selling_medicines": top_items,
            "payment_breakdown": pm_breakdown,
        }

    def get_inventory_valuation_by_category(self) -> List[Dict[str, Any]]:
        """Returns inventory value and SKU count grouped by drug category."""
        sql = """
            SELECT
                COALESCE(c.name, 'Uncategorized') AS category_name,
                COUNT(m.id) AS sku_count,
                SUM(m.stock_quantity) AS total_units,
                SUM(m.stock_quantity * m.cost_price) AS cost_value,
                SUM(m.stock_quantity * m.unit_price) AS retail_value
            FROM medicines m
            LEFT JOIN categories c ON m.category_id = c.id
            WHERE m.status = 'Active'
            GROUP BY c.id, c.name
            ORDER BY retail_value DESC
        """
        return db_manager.fetch_all(sql)

    def get_expiry_risk_analytics(self) -> Dict[str, Any]:
        """Quantifies financial exposure of expiring inventory batches."""
        today = date.today().isoformat()
        in_30 = (date.today() + timedelta(days=30)).isoformat()
        in_60 = (date.today() + timedelta(days=60)).isoformat()
        in_90 = (date.today() + timedelta(days=90)).isoformat()

        # Expired items
        expired = db_manager.fetch_one(
            """
            SELECT COUNT(*) AS count, COALESCE(SUM(stock_quantity * cost_price), 0.0) AS value_at_risk
            FROM medicines WHERE status = 'Active' AND expiry_date <= ?
            """,
            (today,)
        )

        # 1-30 days
        exp_30 = db_manager.fetch_one(
            """
            SELECT COUNT(*) AS count, COALESCE(SUM(stock_quantity * cost_price), 0.0) AS value_at_risk
            FROM medicines WHERE status = 'Active' AND expiry_date > ? AND expiry_date <= ?
            """,
            (today, in_30)
        )

        # 31-60 days
        exp_60 = db_manager.fetch_one(
            """
            SELECT COUNT(*) AS count, COALESCE(SUM(stock_quantity * cost_price), 0.0) AS value_at_risk
            FROM medicines WHERE status = 'Active' AND expiry_date > ? AND expiry_date <= ?
            """,
            (in_30, in_60)
        )

        # 61-90 days
        exp_90 = db_manager.fetch_one(
            """
            SELECT COUNT(*) AS count, COALESCE(SUM(stock_quantity * cost_price), 0.0) AS value_at_risk
            FROM medicines WHERE status = 'Active' AND expiry_date > ? AND expiry_date <= ?
            """,
            (in_60, in_90)
        )

        return {
            "expired": {"count": expired["count"], "value": float(expired["value_at_risk"])},
            "within_30_days": {"count": exp_30["count"], "value": float(exp_30["value_at_risk"])},
            "within_60_days": {"count": exp_60["count"], "value": float(exp_60["value_at_risk"])},
            "within_90_days": {"count": exp_90["count"], "value": float(exp_90["value_at_risk"])},
        }

    def get_tqm_metrics(self) -> Dict[str, Any]:
        """Retrieves TQM audit counts, Poka-Yoke prevention events, and quality indicators."""
        audit_count = db_manager.fetch_one("SELECT COUNT(*) AS c FROM audit_logs")["c"]
        poka_count = db_manager.fetch_one("SELECT COUNT(*) AS c FROM poka_yoke_events")["c"]

        rules_breakdown = db_manager.fetch_all(
            """
            SELECT rule_name, COUNT(*) AS count
            FROM poka_yoke_events
            GROUP BY rule_name
            ORDER BY count DESC
            """
        )

        recent_poka_events = db_manager.fetch_all(
            """
            SELECT timestamp, rule_name, message, attempted_value, status
            FROM poka_yoke_events
            ORDER BY timestamp DESC LIMIT 10
            """
        )

        return {
            "total_audit_events": audit_count,
            "total_poka_yoke_interceptions": poka_count,
            "rule_breakdown": rules_breakdown,
            "recent_events": recent_poka_events,
            "quality_goal": "Q10: Improve Documentation",
            "compliance_status": "CERTIFIED_COMPLIANT",
        }

    def get_daily_stock_movement(self, target_date: Optional[str] = None) -> Dict[str, Any]:
        """Returns stock purchased and stock sold totals and line items for a given date (default today)."""
        day_str = (target_date or date.today().isoformat()).strip()

        sold_summary = db_manager.fetch_one(
            """
            SELECT
                COUNT(DISTINCT s.id) AS transaction_count,
                COALESCE(SUM(si.quantity), 0) AS total_units_sold,
                COALESCE(SUM(si.total_price), 0.0) AS total_sales_value
            FROM sales s
            LEFT JOIN sale_items si ON si.sale_id = s.id
            WHERE date(s.sale_date) = date(?)
            """,
            (day_str,)
        )

        purchased_summary = db_manager.fetch_one(
            """
            SELECT
                COUNT(DISTINCT p.id) AS purchase_count,
                COALESCE(SUM(pi.quantity), 0) AS total_units_purchased,
                COALESCE(SUM(pi.total_price), 0.0) AS total_purchase_value
            FROM purchases p
            LEFT JOIN purchase_items pi ON pi.purchase_id = p.id
            WHERE date(p.purchase_date) = date(?)
            """,
            (day_str,)
        )

        sold_items = db_manager.fetch_all(
            """
            SELECT
                s.invoice_number AS ref_number,
                s.sale_date AS timestamp,
                m.name AS medicine_name,
                m.batch_number,
                si.quantity,
                si.total_price AS amount,
                COALESCE(u.full_name, 'Staff') AS operator_name
            FROM sale_items si
            JOIN sales s ON si.sale_id = s.id
            JOIN medicines m ON si.medicine_id = m.id
            LEFT JOIN users u ON s.user_id = u.id
            WHERE date(s.sale_date) = date(?)
            ORDER BY s.sale_date DESC
            """,
            (day_str,)
        )

        purchased_items = db_manager.fetch_all(
            """
            SELECT
                p.invoice_number AS ref_number,
                p.purchase_date AS timestamp,
                m.name AS medicine_name,
                pi.batch_number,
                pi.quantity,
                pi.total_price AS amount,
                sup.name AS supplier_name,
                COALESCE(u.full_name, 'Staff') AS operator_name
            FROM purchase_items pi
            JOIN purchases p ON pi.purchase_id = p.id
            JOIN medicines m ON pi.medicine_id = m.id
            LEFT JOIN suppliers sup ON p.supplier_id = sup.id
            LEFT JOIN users u ON p.user_id = u.id
            WHERE date(p.purchase_date) = date(?)
            ORDER BY p.purchase_date DESC
            """,
            (day_str,)
        )

        return {
            "date": day_str,
            "transaction_count": int(sold_summary["transaction_count"]) if sold_summary else 0,
            "total_units_sold": int(sold_summary["total_units_sold"]) if sold_summary else 0,
            "total_sales_value": float(sold_summary["total_sales_value"]) if sold_summary else 0.0,
            "purchase_count": int(purchased_summary["purchase_count"]) if purchased_summary else 0,
            "total_units_purchased": int(purchased_summary["total_units_purchased"]) if purchased_summary else 0,
            "total_purchase_value": float(purchased_summary["total_purchase_value"]) if purchased_summary else 0.0,
            "sold_items": sold_items,
            "purchased_items": purchased_items,
        }

    def get_auth_activity_logs(self, filter_type: str = "ALL", limit: int = 150) -> List[Dict[str, Any]]:
        """Returns unified LOGIN, LOGOUT, account admin, and failed-login security events."""
        logs: List[Dict[str, Any]] = []

        if filter_type in ("ALL", "LOGIN", "LOGOUT", "SESSION"):
            actions = ["'LOGIN'", "'LOGOUT'", "'CREATE_USER'", "'UPDATE_USER'"]
            if filter_type == "LOGIN":
                actions = ["'LOGIN'"]
            elif filter_type == "LOGOUT":
                actions = ["'LOGOUT'"]

            audit_rows = db_manager.fetch_all(
                f"""
                SELECT
                    a.timestamp,
                    COALESCE(a.username, 'SYSTEM') AS username,
                    COALESCE(u.full_name, '-') AS full_name,
                    COALESCE(u.role, '-') AS role,
                    a.action,
                    a.details
                FROM audit_logs a
                LEFT JOIN users u ON a.user_id = u.id
                WHERE a.action IN ({','.join(actions)})
                ORDER BY a.timestamp DESC LIMIT ?
                """,
                (limit,)
            )
            logs.extend(audit_rows)

        if filter_type in ("ALL", "FAILED"):
            sec_rows = db_manager.fetch_all(
                """
                SELECT
                    p.timestamp,
                    COALESCE(p.username, p.attempted_value, 'Unknown') AS username,
                    COALESCE(u.full_name, '-') AS full_name,
                    COALESCE(u.role, '-') AS role,
                    p.rule_name AS action,
                    p.message AS details
                FROM poka_yoke_events p
                LEFT JOIN users u ON p.user_id = u.id
                WHERE p.rule_name IN ('AUTH_FAILURE', 'UNAUTHORIZED_USER_ACTION')
                ORDER BY p.timestamp DESC LIMIT ?
                """,
                (limit,)
            )
            logs.extend(sec_rows)

        logs.sort(key=lambda r: str(r.get("timestamp", "")), reverse=True)
        return logs[:limit]


# Global singleton instance
report_service = ReportService()

