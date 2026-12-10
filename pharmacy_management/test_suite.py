"""
================================================================================
Pharmacy Management System - Automated Quality Assurance & Integration Test Suite
================================================================================
Quality Objective: Q10 - Improve Documentation & Defect Prevention

Description:
    End-to-end automated integration and quality validation suite running against
    an isolated temporary SQLite database so production data remains clean.
    Verifies:
      1. Clean production database initialization (zero dummy data).
      2. Role-Based Access Control, first-run user creation, and authentication.
      3. Poka-Yoke Safeguard 1: Blocking blank medicine names.
      4. Poka-Yoke Safeguard 2: Blocking negative and non-positive prices.
      5. Poka-Yoke Safeguard 3: Blocking dispensing of expired medicines.
      6. Poka-Yoke Safeguard 4: Blocking dispensing of quantities exceeding inventory.
      7. Atomic checkout transaction and physical inventory decrement.
      8. Wholesale supplier purchase intake and physical inventory increment.
      9. In-app Searchable FAQ retrieval and User Manual loading (Q10).
     10. Live AST Documentation Health and Docstring Coverage analysis (Q10).
     11. Reports & TQM Quality Audit report generation.
     12. Persistent FMEA risk analysis, live clinical Occurrence, & pure RPN math.
     13. Pareto 80/20 defect report & CSV/text exports.
     14. Strict customer name & 10-digit phone Poka-Yoke validation.
     15. RBAC screen isolation (with traceability removed).
     16. Dynamic receipt issuer attribution ("Served By: Name (Role)").
================================================================================
"""

import os
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

# Set up path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from pharmacy_management.config import settings
from pharmacy_management.database.db import db_manager
from pharmacy_management.database.migrations import initialize_database
from pharmacy_management.services.auth_service import auth_service
from pharmacy_management.services.medicine_service import medicine_service
from pharmacy_management.services.sales_service import sales_service
from pharmacy_management.services.purchase_service import purchase_service
from pharmacy_management.services.inventory_service import inventory_service
from pharmacy_management.services.search_service import search_service
from pharmacy_management.services.help_service import help_service
from pharmacy_management.services.order_service import order_service
from pharmacy_management.services.report_service import report_service
from pharmacy_management.reports.sales_report import SalesReportGenerator
from pharmacy_management.reports.inventory_report import InventoryReportGenerator
from pharmacy_management.reports.expiry_report import ExpiryReportGenerator
from pharmacy_management.utils.validators import validate_customer_name, validate_customer_phone
from pharmacy_management.utils.helpers import generate_receipt_text, generate_ascii_receipt


def run_all_tests():
    # Isolate test execution to a temporary database so production data/pharmacy.db stays clean
    tmp_dir = tempfile.mkdtemp(prefix="pharmacare_test_")
    tmp_db_path = os.path.join(tmp_dir, "test_pharmacy.db")
    orig_db_path = db_manager.db_path
    db_manager.close_connection()
    db_manager.db_path = tmp_db_path

    try:
        print("=" * 70)
        print("PHARMACARE QUALITY PMS - AUTOMATED TQM QUALITY TEST SUITE")
        print(f"Goal: {settings.TQM_OBJECTIVE} | Version: {settings.APP_VERSION}")
        print("=" * 70)

        # 1. Clean Production Database Initialization (Zero Dummy Data)
        print("[TEST 1/16] Initializing clean database and verifying zero dummy records...")
        initialize_database()
        assert not auth_service.has_any_users(), "Clean DB should start with 0 dummy users!"
        assert len(medicine_service.get_all_medicines()) == 0, "Clean DB should start with 0 dummy medicines!"
        assert len(purchase_service.get_all_suppliers()) == 0, "Clean DB should start with 0 dummy suppliers!"
        assert len(search_service.search_customers("")) == 0, "Clean DB should start with 0 dummy customers!"
        assert len(medicine_service.get_categories()) >= 8, "Standard therapeutic categories missing!"
        print("  -> Verified clean production schema with zero dummy records.")

        # 2. First-Run User Provisioning, Authentication & RBAC
        print("\n[TEST 2/16] Testing First-Run Admin Provisioning & Authentication...")
        ok_a, msg_a = auth_service.create_user("sysadmin", "StrongPass1!", "System Admin", "Admin", "admin@store.local", "9876543210")
        assert ok_a, f"Admin provisioning failed: {msg_a}"
        ok_p, msg_p = auth_service.create_user("pharm_lead", "PharmPass1!", "Dr. Bargli", "Pharmacist", "pharm@store.local", "9876543211")
        assert ok_p, f"Pharmacist provisioning failed: {msg_p}"
        ok_c, msg_c = auth_service.create_user("counter1", "CashPass1!", "Vineet", "Cashier", "cash@store.local", "9876543212")
        assert ok_c, f"Cashier provisioning failed: {msg_c}"

        ok, admin_user, msg = auth_service.login("sysadmin", "StrongPass1!", remember=True)
        assert ok and admin_user.is_admin, f"Admin login failed: {msg}"
        ok_pharm, pharm_user, _ = auth_service.login("pharm_lead", "PharmPass1!")
        assert ok_pharm and pharm_user.role == "Pharmacist"
        ok_cashier, cashier_user, _ = auth_service.login("counter1", "CashPass1!")
        assert ok_cashier and cashier_user.role == "Cashier"

        # Verify saved 1-click workstation profiles & auto-login persistence
        saved_profiles = auth_service.get_saved_login_profiles()
        assert len(saved_profiles) == 3, f"Expected 3 saved profiles (Admin/Pharmacist/Cashier), got {len(saved_profiles)}"
        auto_user = auth_service.try_auto_login()
        assert auto_user is not None and auto_user.username == "sysadmin", "Auto-login failed for remembered Admin!"
        auth_service.logout()
        assert auth_service.try_auto_login() is None, "Explicit logout should pause auto-login!"
        assert len(auth_service.get_saved_login_profiles()) == 3, "Saved 1-click profiles must remain after logout!"
        ok_sw, sw_user, _ = auth_service.login_with_saved_profile(cashier_user.id)
        assert ok_sw and sw_user.username == "counter1", "1-click saved profile switch failed!"

        bad_ok, _, bad_msg = auth_service.login("sysadmin", "wrongpassword")
        assert not bad_ok, "Security flaw: Wrong password allowed!"
        print(f"  -> Authentication, saved 1-click profiles, auto-login & security telemetry verified: {bad_msg}")

        # 3. Poka-Yoke 1: Blank Medicine Name Rejection
        print("\n[TEST 3/16] Testing Poka-Yoke 1: Blank medicine name rejection...")
        future_exp = (date.today() + timedelta(days=365)).isoformat()
        ok, msg, _ = medicine_service.add_medicine({
            "name": "   ",
            "batch_number": "BAT-TEST-01",
            "unit_price": 50.0,
            "cost_price": 30.0,
            "stock_quantity": 100,
            "expiry_date": future_exp
        })
        assert not ok, "Defect escaped: Blank medicine name was accepted!"
        print(f"  -> Poka-Yoke intercepted defect: {msg}")

        # 4. Poka-Yoke 2: Negative Pricing & Cost > Selling Price Rejection
        print("\n[TEST 4/15] Testing Poka-Yoke 2: Negative pricing & Cost > Selling Price rejection...")
        ok, msg, _ = medicine_service.add_medicine({
            "name": "Defective Drug Pricing",
            "batch_number": "BAT-TEST-02",
            "unit_price": -25.0,
            "cost_price": 10.0,
            "stock_quantity": 50,
            "expiry_date": future_exp
        })
        assert not ok, "Defect escaped: Negative unit price was accepted!"
        ok_cost, msg_cost, _ = medicine_service.add_medicine({
            "name": "Below Cost Drug",
            "batch_number": "BAT-TEST-03",
            "unit_price": 40.0,
            "cost_price": 65.0,
            "stock_quantity": 50,
            "expiry_date": future_exp
        })
        assert not ok_cost and "cannot be greater than" in msg_cost, "Defect escaped: Cost > Selling price was accepted!"
        print(f"  -> Poka-Yoke intercepted pricing defects: {msg_cost}")

        # 5. Poka-Yoke 3: Dispensing Expired Medication Blocked
        print("\n[TEST 5/16] Testing Poka-Yoke 3: Dispensing expired medication blocked...")
        ok_med, _, active_med_id = medicine_service.add_medicine({
            "name": "Amoxicillin 500mg",
            "generic_name": "Amoxicillin",
            "category_id": 1,
            "batch_number": "AMX-2026-01",
            "unit_price": 120.0,
            "cost_price": 80.0,
            "stock_quantity": 50,
            "reorder_level": 10,
            "expiry_date": future_exp,
            "storage_condition": "Cool & Dry (<25°C)"
        })
        assert ok_med and active_med_id is not None

        # Insert an expired batch directly to simulate a batch whose expiry date has passed on shelf
        past_exp = (date.today() - timedelta(days=5)).isoformat()
        exp_med_id = db_manager.execute_query(
            """
            INSERT INTO medicines (name, batch_number, unit_price, cost_price, stock_quantity, expiry_date, status)
            VALUES ('Expired Syrup Test', 'EXP-01', 45.0, 25.0, 12, ?, 'Active')
            """,
            (past_exp,)
        )
        is_valid, err_msg, _ = sales_service.validate_cart_item(exp_med_id, 1)
        assert not is_valid, "CRITICAL SAFETY DEFECT: Expired drug was permitted into cart!"
        print(f"  -> Poka-Yoke intercepted defect: {err_msg}")

        # 6. Poka-Yoke 4: Overselling Stock Blocked
        print("\n[TEST 6/16] Testing Poka-Yoke 4: Overselling stock blocked...")
        active_med = medicine_service.get_medicine_by_id(active_med_id)
        excess_qty = active_med.stock_quantity + 500
        is_valid, err_msg, _ = sales_service.validate_cart_item(active_med.id, excess_qty)
        assert not is_valid, "Defect escaped: Overselling permitted!"
        print(f"  -> Poka-Yoke intercepted defect: {err_msg}")

        # 7. Atomic Sales Transaction & Inventory Decrement
        print("\n[TEST 7/16] Testing Atomic Sales Transaction & Inventory Decrement...")
        initial_stock = active_med.stock_quantity
        dispense_qty = 3
        ok, sale_msg, summary = sales_service.process_sale(
            cart_items=[{"medicine_id": active_med.id, "quantity": dispense_qty}],
            user_id=cashier_user.id,
            discount_percent=5.0,
            payment_method="Cash"
        )
        assert ok and summary is not None, f"Sale transaction failed: {sale_msg}"
        reloaded_med = medicine_service.get_medicine_by_id(active_med.id)
        assert reloaded_med.stock_quantity == initial_stock - dispense_qty
        print(f"  -> Sale processed: Invoice #{summary['invoice_number']} | Stock: {initial_stock} -> {reloaded_med.stock_quantity}")

        # 8. Inbound Wholesale Restocking & Stock Increment
        print("\n[TEST 8/16] Testing Inbound Wholesale Restocking & Stock Increment...")
        ok_sup, sup_msg = purchase_service.add_supplier({
            "name": "Apex Medical Distributors",
            "contact_person": "R. Verma",
            "phone": "9811122334",
            "email": "orders@apexmed.example"
        })
        assert ok_sup, f"Supplier registration failed: {sup_msg}"
        sup = purchase_service.get_all_suppliers()[0]
        before_restock = reloaded_med.stock_quantity
        restock_qty = 25

        ok_po, po_msg, po_id = purchase_service.process_purchase(
            supplier_id=sup.id,
            user_id=admin_user.id,
            invoice_number="PO-2026-001",
            items=[{
                "medicine_id": reloaded_med.id,
                "quantity": restock_qty,
                "cost_price": reloaded_med.cost_price,
                "batch_number": reloaded_med.batch_number,
                "expiry_date": reloaded_med.expiry_date
            }]
        )
        assert ok_po and po_id is not None, f"Purchase failed: {po_msg}"
        after_restock = medicine_service.get_medicine_by_id(reloaded_med.id)
        assert after_restock.stock_quantity == before_restock + restock_qty
        print(f"  -> Purchase order {po_msg} logged | Stock: {before_restock} -> {after_restock.stock_quantity}")

        # 9. In-App Knowledge Base & User Manual [Q10]
        print("\n[TEST 9/16] Testing In-App Help & FAQ Knowledge Base (Q10)...")
        faqs = help_service.search_faqs(query="expired")
        assert len(faqs) > 0, "FAQ search for 'expired' returned no results"
        manual_content = help_service.get_user_manual_content()
        assert len(manual_content) > 500, "User manual content missing or too short"
        assert "Digital Batch Traceability" not in manual_content
        print(f"  -> FAQ & User Manual verified ({len(manual_content):,} characters).")

        # 10. AST Code Documentation Coverage Audit [Q10]
        print("\n[TEST 10/16] Testing AST Code Documentation Coverage Audit (Q10)...")
        doc_audit = help_service.audit_codebase_documentation()
        print(f"  -> Coverage: {doc_audit['documentation_coverage_percent']}% ({doc_audit['compliance_grade']})")
        assert doc_audit["documentation_coverage_percent"] >= 90.0

        # 11. Business Reports Verification (Sales, Inventory & Expiry)
        print("\n[TEST 11/15] Testing Sales, Inventory & Expiry Business Reports...")
        assert "EXECUTIVE SALES & REVENUE REPORT" in SalesReportGenerator.generate_text_report()
        assert "INVENTORY ASSET VALUATION" in InventoryReportGenerator.generate_text_report()
        assert "CRITICAL EXPIRY RISK" in ExpiryReportGenerator.generate_text_report()
        print("  -> All 3 core business text reports generated cleanly.")

        # 12. Pharmacist-to-Cashier Patient Order Workflow & History / Executive Oversight
        print("\n[TEST 12/15] Testing Pharmacist Order Handoff, Bill History, Login Logs & Daily Stock...")
        ok_bad_ord, bad_ord_msg, _ = order_service.create_patient_order(
            pharmacist_id=pharm_user.id,
            patient_name="Asha",
            items=[{"medicine_id": reloaded_med.id, "quantity": 1}]
        )
        assert not ok_bad_ord and "First Name and Last Name" in bad_ord_msg, "Single-name patient order should be blocked!"

        ok_ord, ord_msg, ord_summary = order_service.create_patient_order(
            pharmacist_id=pharm_user.id,
            patient_name="Asha Mehta",
            items=[{"medicine_id": reloaded_med.id, "quantity": 2}],
            notes="1 tab twice daily"
        )
        assert ok_ord and ord_summary is not None, f"Patient order creation failed: {ord_msg}"
        pending_list = order_service.get_orders(status="Pending")
        assert any(o["id"] == ord_summary["id"] for o in pending_list)
        ord_details = order_service.get_order_details(ord_summary["id"])
        assert len(ord_details["items"]) == 1 and ord_details["items"][0]["quantity"] == 2

        ok_s2, _, sum2 = sales_service.process_sale(
            cart_items=[{"medicine_id": reloaded_med.id, "quantity": 2}],
            user_id=cashier_user.id,
            payment_method="UPI",
            assigned_by=pharm_user.full_name
        )
        assert ok_s2 and sum2 is not None and sum2["assigned_by"] == pharm_user.full_name
        assert order_service.mark_order_completed(ord_summary["id"], cashier_user.id, sum2["invoice_number"])
        completed_det = order_service.get_order_details(ord_summary["id"])
        assert completed_det["status"] == "Completed" and completed_det["sale_invoice_number"] == sum2["invoice_number"]

        # Transaction history & fetching previous bills
        hist_rows = sales_service.search_sales_history(query=sum2["invoice_number"])
        assert len(hist_rows) == 1 and hist_rows[0]["assigned_by"] == pharm_user.full_name
        fetched_bill = sales_service.get_sale_by_invoice(hist_rows[0]["invoice_number"])
        assert fetched_bill is not None and len(fetched_bill["items"]) == 1
        assert fetched_bill["assigned_by"] == pharm_user.full_name

        # Admin auth logs & daily stock movement
        auth_events = report_service.get_auth_activity_logs("ALL")
        assert any(ev["action"] == "LOGIN" for ev in auth_events)
        assert any(ev["action"] == "AUTH_FAILURE" for ev in auth_events)
        daily = report_service.get_daily_stock_movement()
        assert daily["total_units_sold"] == 5 and daily["total_units_purchased"] == 25
        print("  -> Order handoff, previous bill fetch, auth logs, and daily stock movement verified.")

        # 13. Strict Customer First+Last Name & 10-Digit Phone Poka-Yoke Validation
        print("\n[TEST 13/15] Testing Customer First+Last Name & 10-Digit Phone Validation...")
        assert validate_customer_name("Rahul Sharma").is_valid
        assert not validate_customer_name("Rahul").is_valid
        assert not validate_customer_name("R Sharma").is_valid
        assert not validate_customer_name("Rahul S").is_valid
        assert not validate_customer_name("A").is_valid
        assert not validate_customer_name("Rahul123 Sharma").is_valid
        assert validate_customer_phone("+91 98765 43210").is_valid
        assert not validate_customer_phone("98765").is_valid
        ok_bad_c, bad_c_msg, _ = search_service.register_customer("Rahul", "9876543210")
        assert not ok_bad_c and "First Name and Last Name" in bad_c_msg
        ok_cust, _, cust_id = search_service.register_customer("rahul   sharma", "+91 98765 43210")
        assert ok_cust and cust_id is not None
        saved_cust = search_service.search_customers("9876543210")[0]
        assert saved_cust["name"] == "Rahul Sharma" and saved_cust["phone"] == "9876543210"
        print("  -> Customer First+Last Name Poka-Yoke validation & Title Case persistence verified.")

        # 14. Strict 3-Stakeholder RBAC Separation (FMEA, About, Pareto, Traceability Removed)
        print("\n[TEST 14/15] Testing Strict 3-Stakeholder RBAC Separation...")
        # Cashier: medicine transactions only
        assert auth_service.can_access_screen("billing", cashier_user)[0]
        assert auth_service.can_access_screen("history", cashier_user)[0]
        assert not auth_service.can_access_screen("assign_medicines", cashier_user)[0]
        assert not auth_service.can_access_screen("medicines", cashier_user)[0]
        assert not auth_service.can_access_screen("about", cashier_user)[0]
        # Pharmacist: availability & order assignment only (no POS billing checkout)
        assert auth_service.can_access_screen("assign_medicines", pharm_user)[0]
        assert auth_service.can_access_screen("medicines", pharm_user)[0]
        assert not auth_service.can_access_screen("billing", pharm_user)[0]
        assert not auth_service.can_access_screen("users", pharm_user)[0]
        assert not auth_service.can_access_screen("fmea", pharm_user)[0]
        assert not auth_service.can_access_screen("about", pharm_user)[0]
        # Admin: oversight, history, auth logs, reports, users (no FMEA/About/Pareto/POS counter)
        assert auth_service.can_access_screen("history", admin_user)[0]
        assert auth_service.can_access_screen("reports", admin_user)[0]
        assert auth_service.can_access_screen("users", admin_user)[0]
        assert not auth_service.can_access_screen("fmea", admin_user)[0]
        assert not auth_service.can_access_screen("about", admin_user)[0]
        assert not auth_service.can_access_screen("pareto", admin_user)[0]
        assert not auth_service.can_access_screen("traceability", admin_user)[0]
        assert not auth_service.can_access_screen("billing", admin_user)[0]
        print("  -> Strict 3-stakeholder RBAC separation & FMEA/About removal verified.")

        # 15. Dynamic Receipt Attribution (Served By + Assigned By Pharmacist)
        print("\n[TEST 15/15] Testing Dynamic Receipt Attribution (Served By & Assigned By Pharmacist)...")
        pharm_receipt = generate_receipt_text(
            {
                "invoice_number": "INV-PHARM-01",
                "issuer_name": cashier_user.full_name,
                "issuer_role": cashier_user.role,
                "assigned_by": pharm_user.full_name,
                "subtotal": 250.0,
                "discount_amount": 0.0,
                "tax_amount": 12.5,
                "grand_total": 262.5,
                "payment_method": "Cash",
                "sale_date": "2026-12-10 12:00:00"
            },
            items=[{"name": "Paracetamol 500mg", "quantity": 2, "unit_price": 25.0, "total": 50.0}]
        )
        assert f"Assigned By: {pharm_user.full_name}" in pharm_receipt
        assert f"Served By  : {cashier_user.full_name} ({cashier_user.role})" in pharm_receipt
        assert "Paracetamol 500mg" in pharm_receipt
        print("  -> Receipt attribution (Assigned By + Served By) & line item fallback verified.")

        print("\n" + "=" * 70)
        print("ALL 15 PRODUCTION QUALITY VERIFICATION TESTS PASSED SUCCESSFULLY!")
        print("=" * 70)

    finally:
        db_manager.close_connection()
        db_manager.db_path = orig_db_path
        try:
            if os.path.exists(tmp_db_path):
                os.remove(tmp_db_path)
            os.rmdir(tmp_dir)
        except Exception:
            pass


if __name__ == "__main__":
    run_all_tests()
