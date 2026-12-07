"""
================================================================================
Pharmacy Management System - Authentication & User Service
================================================================================
Module: pharmacy_management.services.auth_service
Quality Objective: Q10 - Improve Documentation & Security Traceability

Description:
    Provides user authentication, session state tracking, role-based access
    verification, user account provisioning, and credential auditing.
================================================================================
"""

import secrets
from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime
from pharmacy_management.database.db import db_manager
from pharmacy_management.models.user import User
from pharmacy_management.utils.security import hash_password, verify_password, check_permission
from pharmacy_management.utils.validators import validate_text, validate_email, validate_phone
from pharmacy_management.utils.logger import get_logger

logger = get_logger(__name__)


class AuthService:
    """Service handling operator authentication, user management, and session state."""

    def __init__(self):
        """Initializes the authentication service with an empty session state."""
        self._current_user: Optional[User] = None

    @property
    def current_user(self) -> Optional[User]:
        """Returns the currently authenticated user entity, or None if unauthenticated."""
        return self._current_user

    def has_any_users(self) -> bool:
        """Returns True if at least one operator account exists in the database."""
        row = db_manager.fetch_one("SELECT COUNT(*) AS cnt FROM users")
        return bool(row and int(row.get("cnt", 0)) > 0)

    def login(self, username: str, password: str, remember: bool = False) -> Tuple[bool, Optional[User], str]:
        """Authenticates user credentials and establishes the active session.

        Args:
            username (str): Provided login username.
            password (str): Plain-text password.
            remember (bool): Whether to save workstation quick-login & auto-login state.

        Returns:
            Tuple[bool, Optional[User], str]: (Success, User instance, Status message)
        """
        if not username or not password:
            return False, None, "Username and password cannot be blank."

        row = db_manager.fetch_one(
            "SELECT * FROM users WHERE username = ?",
            (username.strip(),)
        )

        if not row:
            logger.warning("Authentication failed: User '%s' does not exist.", username)
            self._log_security_event("AUTH_FAILURE", username.strip(), f"Login attempt for unknown username '{username.strip()}'.")
            return False, None, "Invalid username or password."

        user = User.from_row(row)
        if not user.is_active:
            logger.warning("Authentication rejected: User '%s' is inactive.", username)
            self._log_security_event("AUTH_FAILURE", user.username, f"Disabled account login attempt for '{user.username}'.", user.id)
            return False, None, "Account is disabled. Please contact an Administrator."

        if not verify_password(password, user.password_hash or "", user.salt or ""):
            logger.warning("Authentication failed: Incorrect password for '%s'.", username)
            self._log_security_event("AUTH_FAILURE", user.username, f"Incorrect password entered for '{user.username}'.", user.id)
            return False, None, "Invalid username or password."

        # Update last_login timestamp
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        db_manager.execute_query(
            "UPDATE users SET last_login = ? WHERE id = ?",
            (now_str, user.id)
        )
        user.last_login = now_str
        self._current_user = user

        if remember:
            self.save_login_profile(user.id, auto_login=True)

        # Audit login
        self._log_audit("LOGIN", "users", user.id, f"User {user.username} logged in successfully.")
        logger.info("User '%s' authenticated successfully (Role: %s).", user.username, user.role)
        return True, user, f"Welcome, {user.full_name}!"

    def logout(self) -> None:
        """Terminates the active user session and pauses auto-login so operator can switch profiles."""
        if self._current_user:
            try:
                db_manager.execute_query(
                    "UPDATE saved_logins SET auto_login = 0 WHERE user_id = ?",
                    (self._current_user.id,)
                )
            except Exception as exc:
                logger.debug("Auto-login pause skipped: %s", exc)
            self._log_audit("LOGOUT", "users", self._current_user.id, f"User {self._current_user.username} logged out.")
            logger.info("User '%s' logged out.", self._current_user.username)
        self._current_user = None

    def save_login_profile(self, user_id: int, auto_login: bool = False) -> bool:
        """Persists a token-backed saved workstation login profile for 1-click sign-in."""
        try:
            if auto_login:
                db_manager.execute_query("UPDATE saved_logins SET auto_login = 0")

            token = secrets.token_urlsafe(32)
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            existing = db_manager.fetch_one("SELECT id FROM saved_logins WHERE user_id = ?", (user_id,))
            if existing:
                db_manager.execute_query(
                    "UPDATE saved_logins SET session_token = ?, auto_login = ?, last_used_at = ? WHERE user_id = ?",
                    (token, 1 if auto_login else 0, now_str, user_id)
                )
            else:
                db_manager.execute_query(
                    """
                    INSERT INTO saved_logins (user_id, session_token, auto_login, saved_at, last_used_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (user_id, token, 1 if auto_login else 0, now_str, now_str)
                )
            return True
        except Exception as exc:
            logger.error("Failed to save login profile for user ID %s: %s", user_id, exc)
            return False

    def forget_login_profile(self, user_id: int) -> None:
        """Removes a saved 1-click profile from the workstation."""
        try:
            db_manager.execute_query("DELETE FROM saved_logins WHERE user_id = ?", (user_id,))
        except Exception as exc:
            logger.debug("Forget profile failed: %s", exc)

    def get_saved_login_profiles(self) -> List[Dict[str, Any]]:
        """Returns active registered staff accounts saved for 1-click workstation sign-in."""
        try:
            return db_manager.fetch_all(
                """
                SELECT u.id AS user_id, u.username, u.full_name, u.role,
                       sl.auto_login, sl.last_used_at
                FROM saved_logins sl
                JOIN users u ON sl.user_id = u.id
                WHERE u.status = 'Active'
                ORDER BY
                    CASE u.role
                        WHEN 'Admin' THEN 1
                        WHEN 'Pharmacist' THEN 2
                        WHEN 'Cashier' THEN 3
                        ELSE 4
                    END,
                    sl.last_used_at DESC
                """
            )
        except Exception:
            return []

    def login_with_saved_profile(self, user_id: int, enable_auto_login: bool = True) -> Tuple[bool, Optional[User], str]:
        """Authenticates an operator directly via their saved workstation token."""
        row = db_manager.fetch_one(
            """
            SELECT u.*
            FROM saved_logins sl
            JOIN users u ON sl.user_id = u.id
            WHERE u.id = ?
            """,
            (user_id,)
        )
        if not row:
            return False, None, "Saved login profile not found. Please sign in with username and password."

        user = User.from_row(row)
        if not user.is_active:
            return False, None, "Account is disabled. Please contact an Administrator."

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        db_manager.execute_query("UPDATE users SET last_login = ? WHERE id = ?", (now_str, user.id))
        if enable_auto_login:
            db_manager.execute_query("UPDATE saved_logins SET auto_login = 0")
            db_manager.execute_query(
                "UPDATE saved_logins SET auto_login = 1, last_used_at = ? WHERE user_id = ?",
                (now_str, user.id)
            )
        else:
            db_manager.execute_query(
                "UPDATE saved_logins SET last_used_at = ? WHERE user_id = ?",
                (now_str, user.id)
            )

        user.last_login = now_str
        self._current_user = user
        self._log_audit("LOGIN", "users", user.id, f"User {user.username} signed in via saved workstation profile.")
        logger.info("User '%s' signed in via saved profile (Role: %s).", user.username, user.role)
        return True, user, f"Welcome back, {user.full_name}!"

    def try_auto_login(self) -> Optional[User]:
        """Automatically restores the last remembered active session on startup if enabled."""
        try:
            row = db_manager.fetch_one(
                """
                SELECT sl.user_id
                FROM saved_logins sl
                JOIN users u ON sl.user_id = u.id
                WHERE sl.auto_login = 1 AND u.status = 'Active'
                ORDER BY sl.last_used_at DESC LIMIT 1
                """
            )
            if not row:
                return None
            ok, user, _ = self.login_with_saved_profile(int(row["user_id"]), enable_auto_login=True)
            return user if ok else None
        except Exception as exc:
            logger.debug("Auto-login check skipped: %s", exc)
            return None

    def has_permission(self, permission_key: str) -> bool:
        """Verifies if the currently logged-in operator holds a specific capability."""
        if not self._current_user:
            return False
        return check_permission(self._current_user.role, permission_key)

    def can_access_screen(self, screen_key: str, user: Optional[User] = None) -> Tuple[bool, str]:
        """Evaluates whether the operator is permitted to open a specific screen view.

        Args:
            screen_key (str): Navigation route key (e.g., 'billing', 'medicines', 'users').
            user (Optional[User]): Explicit user object, or falls back to active session user.

        Returns:
            Tuple[bool, str]: (is_allowed, error_message_if_denied)
        """
        from pharmacy_management.config import settings
        active_user = user or self._current_user
        if not active_user:
            return False, "Access Denied: No active authenticated session."

        role = active_user.role

        allowed_map = {
            settings.ROLE_CASHIER: {
                "dashboard", "billing", "history", "customers", "search", "help"
            },
            settings.ROLE_PHARMACIST: {
                "dashboard", "assign_medicines", "medicines", "inventory", "purchases",
                "suppliers", "customers", "search", "help"
            },
            settings.ROLE_ADMIN: {
                "dashboard", "history", "medicines", "inventory", "purchases",
                "suppliers", "reports", "users", "search", "help"
            }
        }

        allowed_screens = allowed_map.get(role, set())
        if screen_key in allowed_screens:
            return True, ""

        if screen_key == "users":
            err_msg = "Access Denied: Requires Administrator privileges to manage user accounts."
        elif screen_key == "reports":
            err_msg = "Access Denied: Requires Administrator privileges to access Business Reports."
        elif screen_key == "billing":
            err_msg = "Access Denied: POS Counter Billing is restricted to Cashier operators."
        elif screen_key == "assign_medicines":
            err_msg = "Access Denied: Assigning medicines & ordering to Cashier requires Pharmacist privileges."
        elif screen_key in ("medicines", "inventory", "purchases", "suppliers"):
            err_msg = f"Access Denied: Requires Pharmacist or Administrator privileges to access {screen_key.title()}."
        else:
            err_msg = f"Access Denied: '{role}' role does not have authorization to access {screen_key}."

        self._log_security_event(
            "UNAUTHORIZED_USER_ACTION",
            f"{active_user.username}->{screen_key}",
            err_msg,
            active_user.id,
            active_user.username
        )
        return False, err_msg

    def get_all_users(self) -> List[User]:
        """Fetches all registered user accounts sorted by username.

        Returns:
            List[User]: List of User entities.
        """
        rows = db_manager.fetch_all("SELECT * FROM users ORDER BY role, username ASC")
        return [User.from_row(r) for r in rows]

    def get_pharmacists(self) -> List[User]:
        """Fetches all active registered Pharmacist accounts for DR attribution."""
        rows = db_manager.fetch_all(
            "SELECT * FROM users WHERE role = 'Pharmacist' AND status = 'Active' ORDER BY full_name ASC"
        )
        return [User.from_row(r) for r in rows]

    def get_user_by_id(self, user_id: int) -> Optional[User]:
        """Finds user by primary key.

        Args:
            user_id (int): Primary key ID.

        Returns:
            Optional[User]: User entity or None.
        """
        row = db_manager.fetch_one("SELECT * FROM users WHERE id = ?", (user_id,))
        return User.from_row(row) if row else None

    def create_user(
        self,
        username: str,
        password: str,
        full_name: str,
        role: str,
        email: Optional[str] = None,
        phone: Optional[str] = None,
        save_quick_login: bool = True,
        auto_login: bool = False
    ) -> Tuple[bool, str]:
        """Creates a new operator account with encrypted credentials.

        Args:
            username (str): Unique username.
            password (str): Initial password.
            full_name (str): Display name.
            role (str): Operational role.
            email (Optional[str]): Contact email.
            phone (Optional[str]): Contact phone.
            save_quick_login (bool): Save 1-click login profile on this workstation.
            auto_login (bool): Enable auto-login at startup for this user.

        Returns:
            Tuple[bool, str]: (Success, Message)
        """
        # Poka-Yoke Validations
        val_name = validate_text(username, "Username", min_length=3, max_length=30)
        if not val_name:
            return False, val_name.message

        val_pwd = validate_text(password, "Password", min_length=6, max_length=50)
        if not val_pwd:
            return False, val_pwd.message

        val_fname = validate_text(full_name, "Full Name", min_length=2, max_length=100)
        if not val_fname:
            return False, val_fname.message

        if email:
            val_mail = validate_email(email)
            if not val_mail:
                return False, val_mail.message

        if phone:
            val_ph = validate_phone(phone)
            if not val_ph:
                return False, val_ph.message

        # Check duplicate username
        existing = db_manager.fetch_one("SELECT id FROM users WHERE username = ?", (username.strip(),))
        if existing:
            return False, f"Username '{username}' is already in use."

        pwd_hash, salt = hash_password(password)
        try:
            uid = db_manager.execute_query(
                """
                INSERT INTO users (username, password_hash, salt, full_name, role, email, phone, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'Active')
                """,
                (username.strip(), pwd_hash, salt, full_name.strip(), role, email, phone)
            )
            self._log_audit("CREATE_USER", "users", uid, f"Created account for {username} ({role})")
            if save_quick_login:
                self.save_login_profile(uid, auto_login=auto_login)
            return True, f"User '{username}' created successfully."
        except Exception as exc:
            logger.error("Failed to create user: %s", exc)
            return False, f"Database error creating user: {str(exc)}"

    def update_user(
        self,
        user_id: int,
        full_name: str,
        role: str,
        email: Optional[str],
        phone: Optional[str],
        status: str,
        new_password: Optional[str] = None
    ) -> Tuple[bool, str]:
        """Updates an existing operator account details.

        Args:
            user_id (int): Primary key ID.
            full_name (str): Full name.
            role (str): Role string.
            email (Optional[str]): Email.
            phone (Optional[str]): Phone.
            status (str): 'Active' or 'Inactive'.
            new_password (Optional[str]): Optional password reset string.

        Returns:
            Tuple[bool, str]: (Success, Message)
        """
        val_name = validate_text(full_name, "Full Name", min_length=2, max_length=100)
        if not val_name:
            return False, val_name.message

        try:
            if new_password and new_password.strip():
                pwd_hash, salt = hash_password(new_password.strip())
                db_manager.execute_query(
                    """
                    UPDATE users
                    SET full_name = ?, role = ?, email = ?, phone = ?, status = ?,
                        password_hash = ?, salt = ?
                    WHERE id = ?
                    """,
                    (full_name.strip(), role, email, phone, status, pwd_hash, salt, user_id)
                )
            else:
                db_manager.execute_query(
                    """
                    UPDATE users
                    SET full_name = ?, role = ?, email = ?, phone = ?, status = ?
                    WHERE id = ?
                    """,
                    (full_name.strip(), role, email, phone, status, user_id)
                )

            self._log_audit("UPDATE_USER", "users", user_id, f"Updated user ID {user_id} ({full_name})")
            return True, "User updated successfully."
        except Exception as exc:
            logger.error("Failed to update user ID %s: %s", user_id, exc)
            return False, f"Database error: {str(exc)}"

    def _log_audit(self, action: str, entity_type: str, entity_id: Optional[int], details: str) -> None:
        """Internal helper to write audit entries."""
        try:
            uid = self._current_user.id if self._current_user else None
            uname = self._current_user.username if self._current_user else "SYSTEM"
            db_manager.execute_query(
                """
                INSERT INTO audit_logs (user_id, username, action, entity_type, entity_id, details)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (uid, uname, action, entity_type, entity_id, details)
            )
        except Exception as exc:
            logger.error("Audit logging failed: %s", exc)

    def _log_security_event(
        self,
        rule_name: str,
        attempted: str,
        message: str,
        user_id: Optional[int] = None,
        username: Optional[str] = None
    ) -> None:
        """Records authentication and RBAC blocks in poka_yoke_events for live FMEA/Pareto telemetry."""
        try:
            uname = username or (self._current_user.username if self._current_user else attempted)
            db_manager.execute_query(
                """
                INSERT INTO poka_yoke_events (user_id, username, rule_name, attempted_value, message, status)
                VALUES (?, ?, ?, ?, ?, 'BLOCKED')
                """,
                (user_id, uname, rule_name, attempted, message)
            )
        except Exception as exc:
            logger.debug("Security event logging failed: %s", exc)


# Global singleton instance
auth_service = AuthService()
