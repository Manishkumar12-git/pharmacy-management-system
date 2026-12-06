"""
================================================================================
Pharmacy Management System - Database Initialization & Reference Migrations
================================================================================
Module: pharmacy_management.database.migrations
Quality Objective: Q10 - Improve Documentation & Production Data Integrity

Description:
    Initializes relational SQLite database tables, indexes, views, and
    essential non-dummy reference structures (therapeutic categories).
    Contains ZERO dummy customers, suppliers, medicines, or demo passwords.
================================================================================
"""

from pharmacy_management.database.db import db_manager
from pharmacy_management.database.schema import CREATE_TABLES_SQL
from pharmacy_management.utils.logger import get_logger

logger = get_logger(__name__)


def initialize_database() -> None:
    """Executes schema creation scripts and initializes baseline reference tables."""
    logger.info("Initializing production database schema...")
    db_manager.execute_script(CREATE_TABLES_SQL)
    _apply_incremental_migrations()
    seed_default_data()
    logger.info("Database schema and baseline reference initialization complete.")


def _apply_incremental_migrations() -> None:
    """Safely adds incremental columns to existing SQLite databases without losing data."""
    try:
        cols = [r["name"] for r in db_manager.fetch_all("PRAGMA table_info(sales)")]
        if "assigned_by" not in cols:
            db_manager.execute_query("ALTER TABLE sales ADD COLUMN assigned_by TEXT")
            logger.info("Added missing 'assigned_by' column to sales table.")
    except Exception as exc:
        logger.debug("Incremental migration check skipped: %s", exc)


def seed_default_data() -> None:
    """Populates non-dummy structural reference records (therapeutic categories)."""
    _seed_categories()


def _seed_categories() -> None:
    """Seeds standard pharmaceutical therapeutic categories if empty."""
    cat_count = db_manager.fetch_one("SELECT COUNT(*) AS count FROM categories")["count"]
    if cat_count > 0:
        return

    logger.info("Initializing standard pharmaceutical therapeutic categories...")
    categories = [
        ("Antibiotics", "Antimicrobial substances active against bacteria"),
        ("Analgesics & Antipyretics", "Pain relief and fever reduction medications"),
        ("Cardiovascular", "Antihypertensive and cardiac regulation drugs"),
        ("Antidiabetic", "Blood glucose regulation and insulin management"),
        ("Vitamins & Supplements", "Dietary supplements, micronutrients, and minerals"),
        ("Dermatology", "Topical treatments, ointments, and skin care agents"),
        ("Gastrointestinal", "Antacids, proton pump inhibitors, and antiemetics"),
        ("Respiratory", "Bronchodilators, antihistamines, and cough syrups"),
    ]

    for name, desc in categories:
        db_manager.execute_query(
            "INSERT INTO categories (name, description) VALUES (?, ?)",
            (name, desc)
        )
