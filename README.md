# ⚕ PharmaCare Quality PMS

> **Desktop Pharmacy Management System engineered in Python (Tkinter & SQLite)**  
> Role-separated workflows for **Admin**, **Pharmacist**, and **Cashier** with strict Poka-Yoke input safeguards.

---

## Quick Start

1. **Clone the repository:**
   ```bash
   git clone https://github.com/Manishkumar12-git/pharmacy-management-system.git
   cd pharmacy-management-system
   ```

2. **Run the desktop application (Python 3.10+, zero external pip dependencies):**
   ```bash
   python pharmacy_management/main.py
   ```
   *(On Windows PowerShell, use `py pharmacy_management\main.py`.)*

3. **Run the automated verification suite:**
   ```bash
   py pharmacy_management/test_suite.py
   ```

---

## Key Features & Stakeholder Roles

- **Admin (Executive Oversight):** Staff login/logout activity logs, daily stock purchased & sold summaries, searchable transaction history with itemized previous bill fetching, Business Reports (Sales, Inventory Valuation, Expiry Risk), and staff account provisioning.
- **Pharmacist (Clinical Availability & Assignment):** Medicine catalog & expiry safety checks, inbound restocking, supplier management, and patient medicine assignment dispatched directly to the Cashier counter (`Assign & Order to Cashier`).
- **Cashier (Counter Billing & Transactions):** Incoming Pharmacist order queue loader (`Load Order`), POS counter billing with `Assigned By` Pharmacist attribution on bills/receipts, bill history lookup, and customer registration.
- **Poka-Yoke Error Prevention:**
  - Blocks expired medicines and quantities exceeding available stock at both assignment and billing.
  - Blocks medicine creation/updates when Cost Price exceeds Selling Price.
  - Enforces **First Name + Last Name** and **exact 10-digit phone** criteria for patient/customer registration.
- **1-Click Saved Workstation Logins:** Registered staff accounts persist securely in SQLite (`saved_logins`) for automatic sign-in and 1-click profile switching.

See [pharmacy_management/README.md](pharmacy_management/README.md) and [pharmacy_management/docs/USER_MANUAL.md](pharmacy_management/docs/USER_MANUAL.md) for full architecture and operational documentation.
