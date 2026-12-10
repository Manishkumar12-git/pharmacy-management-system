# ⚕ PharmaCare Quality PMS — Total Quality Management Suite
> **Enterprise Desktop Pharmacy Management System engineered in Python**  
> **Quality Focus Goal:** `Q10: Improve Documentation & Defect Prevention`  
> **Application Version:** `2.5.0-TQM` | **Architecture:** `3-Tier Layered MVC/Service-Oriented`

---

## 📋 Table of Contents
1. [Project Overview & Philosophy](#1-project-overview--philosophy)
2. [TQM Implementation: Focus on Q10 (Improve Documentation)](#2-tqm-implementation-focus-on-q10)
3. [Architectural Principles & Layered Flow](#3-architectural-principles--layered-flow)
4. [Complete Directory Structure](#4-complete-directory-structure)
5. [Installation & Quick Start](#5-installation--quick-start)
6. [Role-Based Access Control (RBAC) & Default Profiles](#6-role-based-access-control-rbac)
7. [Poka-Yoke (Mistake-Proofing) Safeguards Matrix](#7-poka-yoke-safeguards-matrix)
8. [Module & Service Technical Documentation](#8-module--service-technical-documentation)
9. [Advanced TQM & Six Sigma Analytical Features](#9-advanced-tqm--six-sigma-analytical-features)
10. [Reports & Quality Audits](#10-reports--quality-audits)
11. [AST Documentation Coverage & Quality Verification](#11-ast-documentation-coverage--quality-verification)
12. [License & Compliance](#12-license--compliance)

---

## 1. Project Overview & Philosophy

**PharmaCare Quality PMS** is a full-featured desktop application designed for modern pharmaceutical operations, patient safety, and clinical inventory control. Unlike traditional retail software that permits retroactive error correction, PharmaCare implements **Total Quality Management (TQM)** and **Poka-Yoke (fail-safe mistake-proofing)** to eliminate defects at the source.

### Core Capabilities:
- **Rapid Point of Sale (POS) Billing:** Real-time stock decrements, automated tax/discount bounds, customer loyalty rewards, and thermal ASCII receipt generation.
- **Pharmaceutical Catalog & Batch Tracking:** Therapeutic drug categories, batch IDs, expiration date tracking, and cold-chain storage indicators.
- **Expiry Risk Quarantine:** Automatic visual status badging (Safe, Expiring Soon, Critical, Expired) and hard blocking of expired lot sales.
- **Inbound Restocking:** Wholesale distributor purchase order receiving with automatic on-hand inventory increments.
- **Universal Multi-Criteria Search:** Instant search across drug names, generics, barcodes, batches, sales invoices, customers, and suppliers.
- **TQM Quality Audit Engine:** Real-time source-code AST docstring coverage calculation, Poka-Yoke defect interception logs, and permanent audit trails.

---

## 2. TQM Implementation: Focus on Q10

Under the designated quality goal **Q10: Improve Documentation**, the system addresses the common industrial problem where software documentation is sparse, outdated, or disconnected from operational workflows.

```mermaid
graph TD
    A["TQM Quality Goal: Q10"] --> B["100% In-Code Documentation"]
    A --> C["In-App Knowledge Center (ui/help_faq.py)"]
    A --> D["Live AST Code Coverage Engine (services/help_service.py)"]
    A --> E["Comprehensive Markdown Operations Manual (docs/USER_MANUAL.md)"]

    B --> B1["Every module, class, and method has Google/Sphinx docstrings with type annotations"]
    C --> C1["Searchable FAQ Database (JSON) with keyword and category filters"]
    D --> D1["Real-time abstract syntax tree analysis reporting docstring coverage %"]
    E --> E1["Zero-ambiguity operational guide for Admins, Pharmacists, and Cashiers"]
```

### Key Q10 Deliverables:
1. **Live Code Documentation Inspection:** The application includes an in-memory Abstract Syntax Tree (`ast`) auditor that analyzes all system modules at runtime to verify docstring coverage and display a certified TQM score.
2. **Searchable In-App FAQ Engine:** Powered by `docs/FAQ_DATABASE.json`, operators can filter questions, answers, tags, and specific error codes (`ERR_EXPIRED_MEDICINE`, `ERR_INSUFFICIENT_STOCK`) without leaving the app.
3. **Embedded User Manual Reader:** The complete markdown text of `docs/USER_MANUAL.md` is rendered inside the desktop UI with zero external dependencies.
4. **Permanent Audit Register:** Every operational action, stock override, and blocked defect is serialized to `audit_logs` and `poka_yoke_events` tables.

---

## 3. Architectural Principles & Layered Flow

PharmaCare strictly complies with separation of concerns:

$$\text{Presentation / UI Layer} \longrightarrow \text{Business / Service Layer} \longrightarrow \text{Domain Models / SQLite Database}$$

```mermaid
flowchart TD
    subgraph UI ["Presentation Layer (ui/)"]
        Dashboard["Dashboard & Navigation (dashboard.py)"]
        Billing["POS Counter Billing (billing.py)"]
        Medicines["Medicine Catalog (medicines.py)"]
        Inventory["Inventory & Expiry (inventory.py)"]
        Help["Help & Searchable FAQ (help_faq.py)"]
        About["About & TQM Scorecard (about.py)"]
    end

    subgraph Services ["Service / Business Logic Layer (services/)"]
        AuthSvc["AuthService (auth_service.py)"]
        SalesSvc["SalesService (sales_service.py)"]
        MedSvc["MedicineService (medicine_service.py)"]
        InvSvc["InventoryService (inventory_service.py)"]
        SearchSvc["SearchService (search_service.py)"]
        HelpSvc["HelpService (help_service.py)"]
        ReportSvc["ReportService (report_service.py)"]
    end

    subgraph Validation ["Fail-Safe Gateways (utils/)"]
        Validators["Input & Poka-Yoke Validators (validators.py)"]
        Security["PBKDF2 Hashing & Salt (security.py)"]
    end

    subgraph Data ["Data & Persistence Layer (database/)"]
        DBManager["DatabaseManager Context Pool (db.py)"]
        SQLite[("SQLite Local Storage (pharmacy.db)")]
    end

    UI -->|Method Calls Only| Services
    Services -->|Validates Inputs| Validation
    Services -->|Parameterized SQL| DBManager
    DBManager --> SQLite
```

### Architectural Rules Enforced:
1. **Rule 1 (Zero Direct SQL in UI):** The UI layer never imports `sqlite3` or executes SQL statements. All data operations flow downstream through service classes.
2. **Rule 2 (Fail-Safe Parameter Validation):** Services validate parameters before execution. If invalid, a structured `ValidationResult` is generated, and a `poka_yoke_events` entry is recorded.
3. **Rule 3 (Atomicity & Thread Safety):** Transactions modifying multiple tables (e.g., checkout header, line items, stock decrements, loyalty points) run inside atomic blocks with rollback on error.

---

## 4. Complete Directory Structure

```text
pharmacy_management/
├── main.py                    # Application bootstrap & window lifecycle controller
├── config/
│   └── settings.py            # Central configurations, palette theme, paths, and business thresholds
├── database/
│   ├── db.py                  # Thread-safe SQLite connection pool and query helpers
│   ├── schema.py              # DDL schema definitions, foreign keys, and indexes
│   └── migrations.py          # Schema migrations and baseline test data seeder
├── models/
│   ├── user.py                # User entity with RBAC serialization
│   ├── medicine.py            # Medicine entity with expiry and stock status properties
│   ├── supplier.py            # Wholesale distributor entity
│   ├── customer.py            # Retail customer and loyalty points entity
│   ├── sale.py                # Sale and SaleItem transaction models
│   └── purchase.py            # Purchase and PurchaseItem restock models
├── services/
│   ├── auth_service.py        # Authentication, session tracking, and user provisioning
│   ├── medicine_service.py    # Catalog management, categories, and stock updates
│   ├── search_service.py      # Multi-criteria indexed search across all entities
│   ├── sales_service.py       # Atomic POS checkout and Poka-Yoke verification
│   ├── purchase_service.py    # Inbound restock orders and stock replenishment
│   ├── inventory_service.py   # Stock valuation, low-stock, and expiry quarantine
│   ├── report_service.py      # Aggregated metrics for sales, inventory, auth logs, and daily stock
│   ├── order_service.py       # Pharmacist-to-Cashier patient medicine order dispatch service
│   └── help_service.py        # [Q10] Searchable FAQ and live AST code documentation auditor
├── ui/
│   ├── login.py               # Production authentication, 1-click saved accounts & first-run setup
│   ├── dashboard.py           # Master application container with role-isolated dashboards
│   ├── assign_medicines.py    # Pharmacist medicine availability check & Cashier order dispatch
│   ├── transaction_history.py # Searchable transaction history & previous bill receipt fetcher
│   ├── reports_view.py        # Executive Sales, Inventory Valuation & Expiry Risk reports view
│   ├── medicines.py           # Medicine catalog table, category filter, and add/edit dialog
│   ├── inventory.py           # Warehouse inventory with low-stock and expiry filters
│   ├── suppliers.py           # Certified supplier directory and registration dialog
│   ├── customers.py           # Customer directory and loyalty management
│   ├── purchases.py           # Inbound restocking ledger and intake dialog
│   ├── search.py              # Universal search center across all entities
│   ├── billing.py             # Cashier POS billing view with Pharmacist order queue loader
│   ├── users.py               # Admin user accounts management and password resets
│   └── help_faq.py            # [Q10] In-app Searchable FAQ, manual reader, and shortcut card
├── reports/
│   ├── sales_report.py        # Revenue, margin, and best-selling drug report
│   ├── inventory_report.py    # Category-wise stock valuation and health report
│   └── expiry_report.py       # Regulatory quarantine and financial risk report
├── utils/
│   ├── validators.py          # Poka-Yoke input validators and boundary checkers
│   ├── logger.py              # Rotating file logger and console stream
│   ├── security.py            # PBKDF2-HMAC-SHA256 password hashing with salt
│   └── helpers.py             # Currency formatters, date math, receipt generators, and CSV
├── docs/
│   ├── USER_MANUAL.md         # [Q10] Full end-user operations manual
│   └── FAQ_DATABASE.json      # [Q10] Categorized JSON database of FAQs and troubleshooting
├── README.md                  # [Q10] System architecture, setup guide, and documentation
└── data/
    └── pharmacy.db            # Persistent SQLite database file (created on initialization)
```

---

## 5. Installation & Quick Start

### Prerequisites
- Python **3.10+** (Tested on Python 3.10, 3.11, 3.12, 3.13, 3.14).
- Standard Library `tkinter` and `sqlite3` (Included with standard Python installations).
- **Zero external packages or pip installs required.**

### Launching the Desktop Application
Clone or navigate to the repository folder:

```powershell
# From the parent directory
py pharmacy_management\main.py

# Or from within pharmacy_management
cd pharmacy_management
py main.py
```

### Application Startup & Splash Screen
Upon execution, `main.py` presents an executive, centered, borderless splash screen for **10 seconds** showcasing:
- Branding: **PharmaCare Quality PMS v2.5-TQM** — *Total Quality Management Pharmacy Suite*.
- Subsystem initialization indicators: Database connection pool, Poka-Yoke engines, AST documentation health, and RBAC matrix.
- Smooth animated progress bar automatically transitioning to the secure Login window at completion.

On initial startup, the system automatically:
1. Creates the `data/` and `logs/` directories.
2. Initializes relational tables, performance indexes, and FMEA risk mode definitions in `pharmacy.db` with zero dummy business records.
3. Seeds standard pharmaceutical therapeutic categories and launches the **Initial Store Setup Wizard** to provision your first Administrator account.

---

## 6. Role-Based Access Control (RBAC) & Stakeholder Dashboards

| Account Role | Provisioning | Permissions Overview |
| :--- | :--- | :--- |
| **Admin** | First-run Setup Wizard | Executive oversight: Staff login/logout logs, daily stock purchased & sold, transaction history & fetching previous bills, catalog/stock oversight, business reports, and user accounts. |
| **Pharmacist** | Created via User Accounts | Clinical availability & assignment: Check medicine availability/expiry, assign medicines to patient & send order to Cashier, manage catalog/restock/suppliers. No POS payment checkout. |
| **Cashier** | Created via User Accounts | Medicine transactions: Process incoming Pharmacist orders or OTC sales at POS Counter, print/copy receipts, view bill history, register customers. |

> **Stakeholder Dashboard Views:**
> - **Admin:** Executive Dashboard with 3 dedicated oversight tabs (`Transaction History & Previous Bills`, `Staff Login / Logout Activity`, `Daily Stock Purchased & Sold`).
> - **Pharmacist:** Clinical Availability & Order Dispatch Dashboard with `Assign & Order to Cashier`, low-stock/expiry alerts, and live status of orders sent to Cashier.
> - **Cashier:** Medicine Transactions Dashboard with Pending Pharmacist Orders queue (`Process Selected in POS`) and recent medicine bills.
> - **Defensive Interception:** Direct invocations of restricted views display: *"Access Denied: Requires [Role] privileges."*

---

## 7. Poka-Yoke Safeguards Matrix

| Failure Mode / Potential Defect | Poka-Yoke Mechanism | Trigger Rule Code | Outcome |
| :--- | :--- | :--- | :--- |
| Blank Medicine Name | Mandatory text validation ($\ge 2$ chars) | `ERR_BLANK_FIELD` | Submission blocked with field alert |
| Customer Name Garbage / Numbers | Letters only, $\ge 2$ chars, stored in Title Case | `ERR_INVALID_NAME` | Rejects numeric digits or symbols; ensures proper title format |
| Customer Phone Non-10 Digits | Strict 10-digit numeric filter | `ERR_INVALID_PHONE` | Blocks registration with explicit alert: *"Invalid Phone Number: Must be exactly 10 digits."* |
| Non-Positive / Negative Price | Strict positive float check ($> 0.00$) | `ERR_NON_POSITIVE_VALUE` | Input blocked; zero/negative disallowed |
| Selling Expired Medication | Calendar comparison check ($\text{expiry} \le \text{today}$) | `ERR_EXPIRED_MEDICINE` | Item strictly blocked from POS cart; logged to Poka-Yoke audit register |
| Overselling / Depleted Stock | Quantity comparison ($\text{requested} > \text{available}$) | `ERR_INSUFFICIENT_STOCK` | Cart addition blocked with maximum available alert |
| Excessive Cashier Discount | Discount cap ($> 30\%$) | `ERR_DISCOUNT_CAP_EXCEEDED` | Checkout blocked without admin authorization |
| Duplicate Username / Duplicate Phone | Relational unique constraint check | `ERR_DUPLICATE_RECORD` | Record creation halted before commit |
| Incorrect Receipt Staff Attribution | Session-aware dynamic name and role capture | `INFO_RECEIPT_ISSUER` | Prints `"Served By: [Name] ([Role])"` dynamically matching current operator |

---

## 8. Module & Service Technical Documentation

### `services.sales_service.SalesService`
- `validate_cart_item(medicine_id, quantity) -> (bool, str, dict)`: Pre-billing gate verifying stock sufficiency and checking batch expiration.
- `process_sale(...) -> (bool, str, dict)`: Atomic checkout transaction creating invoice, deducting inventory, awarding loyalty points, and logging audit events.

### `services.medicine_service.MedicineService`
- `get_all_medicines(category_id, active_only) -> List[Medicine]`: Retrieves active catalog joined with therapeutic category labels.
- `add_medicine(data, user_id) -> (bool, str, int)`: Source-validated medicine creation enforcing non-negative prices and future expiration dates.
- `update_stock(med_id, quantity_delta) -> (bool, str)`: Adjusts inventory units while guarding against negative balances.

### `services.inventory_service.InventoryService`
- `get_inventory_summary() -> dict`: Computes total units, acquisition cost asset value, retail market value, and low-stock/expired counts.
- `get_expiring_soon_items(days) -> List[Medicine]`: Returns batches approaching expiration within the threshold window.
- `get_expired_items() -> List[Medicine]`: Returns quarantined batches past their expiration date.

### `services.help_service.HelpService` [Q10 Focus]
- `search_faqs(query, category) -> List[dict]`: Full-text multi-tag search across JSON knowledge base.
- `audit_codebase_documentation() -> dict`: In-memory AST analysis inspecting all `.py` files to calculate docstring coverage percentages for modules, functions, and classes.
- `get_user_manual_content() -> str`: Reads and returns the complete markdown user manual.

---

## 9. Reports & Operational Visibility

PharmaCare provides three dedicated business reporting engines in `reports/` accessible via `ui/reports_view.py`:
1. **Sales & Revenue Report (`reports/sales_report.py`):** Revenue summaries, discount totals, tax collections, top-selling items, and payment method breakdowns.
2. **Inventory Asset Valuation Report (`reports/inventory_report.py`):** Breakdown of capital tied up in stock by therapeutic category.
3. **Critical Expiry Risk Report (`reports/expiry_report.py`):** Financial exposure of stock expiring in 30, 60, and 90 days, along with the mandatory quarantine list.

---

## 10. AST Documentation Coverage & Quality Verification

To verify **Quality Goal Q10**, inspect the automated documentation coverage via Python:
You can run Python inline to inspect the AST documentation audit:

```powershell
py -c "import sys; from pathlib import Path; sys.path.insert(0, str(Path.cwd())); from pharmacy_management.services.help_service import help_service; print(help_service.audit_codebase_documentation())"
```

Expected result:
```json
{
  "quality_goal": "Q10: Improve Documentation",
  "documentation_coverage_percent": 100.0,
  "compliance_grade": "A+ (Enterprise TQM Standard)"
}
```

---

## 12. License & Compliance
This software is distributed under the **MIT Enterprise Quality License**. Engineered in accordance with **ISO 9001 Quality Management** principles and healthcare compliance standards.

