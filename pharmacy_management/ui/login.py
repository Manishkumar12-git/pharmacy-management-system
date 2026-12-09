"""
================================================================================
Pharmacy Management System - Authentication & First-Run Setup Screens
================================================================================
Module: pharmacy_management.ui.login
Quality Objective: Q10 - Improve Documentation & Production Security

Description:
    Renders the production authentication screen with saved workstation
    1-click account cards for already-registered staff (Admin, Pharmacist,
    Cashier) and the first-run Administrator onboarding setup wizard.
    Contains zero demo credentials or hardcoded passwords.
    Strictly free of SQL queries.
================================================================================
"""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Callable, List, Dict, Any
from pharmacy_management.config import settings
from pharmacy_management.services.auth_service import auth_service
from pharmacy_management.models.user import User


class LoginFrame(ttk.Frame):
    """Production user authentication view with saved registered account 1-click sign-in."""

    def __init__(self, parent: tk.Widget, on_login_success: Callable[[User], None]):
        """Initializes login view.

        Args:
            parent (tk.Widget): Host container.
            on_login_success (Callable[[User], None]): Callback triggered upon successful authentication.
        """
        super().__init__(parent)
        self.on_login_success = on_login_success
        self.pack(fill=tk.BOTH, expand=True)

        self._init_ui()

    def _init_ui(self) -> None:
        """Constructs layout components, saved profile cards, and credential form."""
        self.configure(style="Main.TFrame")

        card_outer = tk.Frame(self, bg=settings.THEME["BACKGROUND"])
        card_outer.place(relx=0.5, rely=0.5, anchor=tk.CENTER)

        self.card = tk.Frame(
            card_outer,
            bg=settings.THEME["SURFACE"],
            highlightbackground=settings.THEME["BORDER"],
            highlightthickness=1,
            padx=40,
            pady=30
        )
        self.card.pack()

        tk.Label(
            self.card,
            text="⚕ PharmaCare Quality PMS",
            font=(settings.THEME["FONT_FAMILY"], 18, "bold"),
            fg=settings.THEME["PRIMARY"],
            bg=settings.THEME["SURFACE"]
        ).pack(pady=(0, 4))

        tk.Label(
            self.card,
            text=f"Total Quality Management Suite ({settings.APP_VERSION})",
            font=(settings.THEME["FONT_FAMILY"], 9),
            fg=settings.THEME["TEXT_MUTED"],
            bg=settings.THEME["SURFACE"]
        ).pack(pady=(0, 18))

        # 1. Saved Registered Staff Profiles (1-Click Sign In — zero re-typing)
        self.saved_container = tk.Frame(self.card, bg=settings.THEME["SURFACE"])
        self._render_saved_profiles()

        # 2. Standard Manual Credential Login
        tk.Label(
            self.card,
            text="Username",
            font=(settings.THEME["FONT_FAMILY"], 10, "bold"),
            fg=settings.THEME["TEXT_MAIN"],
            bg=settings.THEME["SURFACE"]
        ).pack(anchor="w", pady=(0, 2))

        self.ent_user = ttk.Entry(self.card, width=36, font=(settings.THEME["FONT_FAMILY"], 10))
        self.ent_user.pack(fill="x", pady=(0, 12))
        self.ent_user.focus_set()

        tk.Label(
            self.card,
            text="Password",
            font=(settings.THEME["FONT_FAMILY"], 10, "bold"),
            fg=settings.THEME["TEXT_MAIN"],
            bg=settings.THEME["SURFACE"]
        ).pack(anchor="w", pady=(0, 2))

        self.ent_pwd = ttk.Entry(self.card, width=36, show="•", font=(settings.THEME["FONT_FAMILY"], 10))
        self.ent_pwd.pack(fill="x", pady=(0, 10))
        self.ent_pwd.bind("<Return>", lambda _: self._handle_login())

        self.var_remember = tk.BooleanVar(value=True)
        tk.Checkbutton(
            self.card,
            text="Save login on this workstation (auto sign-in)",
            variable=self.var_remember,
            font=(settings.THEME["FONT_FAMILY"], 8),
            fg=settings.THEME["TEXT_MAIN"],
            bg=settings.THEME["SURFACE"],
            activebackground=settings.THEME["SURFACE"]
        ).pack(anchor="w", pady=(0, 8))

        self.lbl_error = tk.Label(
            self.card,
            text="",
            font=(settings.THEME["FONT_FAMILY"], 9),
            fg=settings.THEME["DANGER"],
            bg=settings.THEME["SURFACE"],
            wraplength=310
        )
        self.lbl_error.pack(fill="x", pady=(0, 8))

        tk.Button(
            self.card,
            text="Sign In to System",
            font=(settings.THEME["FONT_FAMILY"], 10, "bold"),
            bg=settings.THEME["PRIMARY"],
            fg=settings.THEME["TEXT_LIGHT"],
            activebackground=settings.THEME["PRIMARY_HOVER"],
            activeforeground=settings.THEME["TEXT_LIGHT"],
            relief=tk.FLAT,
            cursor="hand2",
            pady=9,
            command=self._handle_login
        ).pack(fill="x", pady=(0, 12))

        tk.Label(
            self.card,
            text="Authorized Pharmacy Personnel Only • Role-Based Access Enforced",
            font=(settings.THEME["FONT_FAMILY"], 8),
            fg=settings.THEME["TEXT_MUTED"],
            bg=settings.THEME["SURFACE"]
        ).pack()

    def _render_saved_profiles(self) -> None:
        """Displays saved registered staff accounts for 1-click sign-in."""
        for child in list(self.saved_container.winfo_children()):
            child.destroy()

        profiles: List[Dict[str, Any]] = auth_service.get_saved_login_profiles()
        if not profiles:
            self.saved_container.pack_forget()
            return

        self.saved_container.pack(fill="x", pady=(0, 14))

        tk.Label(
            self.saved_container,
            text="Saved Accounts (1-Click Sign In)",
            font=(settings.THEME["FONT_FAMILY"], 9, "bold"),
            fg=settings.THEME["PRIMARY"],
            bg=settings.THEME["SURFACE"]
        ).pack(anchor="w", pady=(0, 6))

        role_icons = {
            settings.ROLE_ADMIN: "🛡️",
            settings.ROLE_PHARMACIST: "🩺",
            settings.ROLE_CASHIER: "🛒",
        }

        for prof in profiles:
            row = tk.Frame(self.saved_container, bg=settings.THEME["SURFACE"])
            row.pack(fill="x", pady=2)

            uid = int(prof["user_id"])
            icon = role_icons.get(prof["role"], "👤")
            btn_text = f"{icon} {prof['full_name']}  ({prof['role']})"

            tk.Button(
                row,
                text=btn_text,
                font=(settings.THEME["FONT_FAMILY"], 9, "bold"),
                bg=settings.THEME["SURFACE_ALT"],
                fg=settings.THEME["TEXT_MAIN"],
                activebackground=settings.THEME["PRIMARY_LIGHT"],
                activeforeground=settings.THEME["PRIMARY"],
                anchor="w",
                relief=tk.GROOVE,
                cursor="hand2",
                padx=10,
                pady=5,
                command=lambda u=uid: self._handle_saved_login(u)
            ).pack(side=tk.LEFT, fill="x", expand=True)

            tk.Button(
                row,
                text="✕",
                font=(settings.THEME["FONT_FAMILY"], 8),
                bg=settings.THEME["SURFACE_ALT"],
                fg=settings.THEME["TEXT_MUTED"],
                relief=tk.GROOVE,
                cursor="hand2",
                padx=6,
                pady=5,
                command=lambda u=uid, n=prof["full_name"]: self._handle_forget_profile(u, n)
            ).pack(side=tk.RIGHT, padx=(4, 0))

        ttk.Separator(self.saved_container, orient=tk.HORIZONTAL).pack(fill="x", pady=(10, 0))

    def _handle_saved_login(self, user_id: int) -> None:
        """Signs in directly using the saved workstation profile."""
        success, user, message = auth_service.login_with_saved_profile(user_id, enable_auto_login=True)
        if success and user:
            self.lbl_error.config(text="")
            self.on_login_success(user)
        else:
            self.lbl_error.config(text=message)
            self._render_saved_profiles()

    def _handle_forget_profile(self, user_id: int, full_name: str) -> None:
        """Removes a saved 1-click profile after confirmation."""
        if messagebox.askyesno("Remove Saved Login", f"Remove saved 1-click sign-in for '{full_name}' from this workstation?"):
            auth_service.forget_login_profile(user_id)
            self._render_saved_profiles()

    def _handle_login(self) -> None:
        """Gathers input, queries downstream AuthService, and handles outcomes."""
        username = self.ent_user.get().strip()
        password = self.ent_pwd.get().strip()

        if not username or not password:
            self.lbl_error.config(text="Please enter both username and password.")
            return

        success, user, message = auth_service.login(
            username,
            password,
            remember=bool(self.var_remember.get())
        )
        if success and user:
            self.lbl_error.config(text="")
            self.on_login_success(user)
        else:
            self.lbl_error.config(text=message)


class InitialSetupFrame(ttk.Frame):
    """First-run onboarding view to provision the initial Pharmacy Administrator account."""

    def __init__(self, parent: tk.Widget, on_setup_complete: Callable[[User], None]):
        """Initializes first-run administrator setup view.

        Args:
            parent (tk.Widget): Host container.
            on_setup_complete (Callable[[User], None]): Callback executed after admin creation & sign-in.
        """
        super().__init__(parent)
        self.on_setup_complete = on_setup_complete
        self.pack(fill=tk.BOTH, expand=True)

        self._init_ui()

    def _init_ui(self) -> None:
        """Builds clean onboarding form for initial administrator creation."""
        self.configure(style="Main.TFrame")

        card_outer = tk.Frame(self, bg=settings.THEME["BACKGROUND"])
        card_outer.place(relx=0.5, rely=0.5, anchor=tk.CENTER)

        card = tk.Frame(
            card_outer,
            bg=settings.THEME["SURFACE"],
            highlightbackground=settings.THEME["PRIMARY"],
            highlightthickness=1,
            padx=38,
            pady=30
        )
        card.pack()

        tk.Label(
            card,
            text="⚕ Initial Pharmacy Store Setup",
            font=(settings.THEME["FONT_FAMILY"], 17, "bold"),
            fg=settings.THEME["PRIMARY"],
            bg=settings.THEME["SURFACE"]
        ).pack(pady=(0, 4))

        tk.Label(
            card,
            text="Create the primary System Administrator account to begin live operations.",
            font=(settings.THEME["FONT_FAMILY"], 9),
            fg=settings.THEME["TEXT_MUTED"],
            bg=settings.THEME["SURFACE"]
        ).pack(pady=(0, 18))

        form = tk.Frame(card, bg=settings.THEME["SURFACE"])
        form.pack(fill=tk.X)

        fields = [
            ("Administrator Full Name *", "ent_full_name", False),
            ("Admin Username *", "ent_username", False),
            ("Password (min 6 chars) *", "ent_password", True),
            ("Confirm Password *", "ent_confirm", True),
            ("Email Address (Optional)", "ent_email", False),
            ("Contact Phone (Optional)", "ent_phone", False),
        ]

        self.entries = {}
        for idx, (label_txt, key, is_secret) in enumerate(fields):
            tk.Label(
                form,
                text=label_txt,
                font=(settings.THEME["FONT_FAMILY"], 9, "bold"),
                fg=settings.THEME["TEXT_MAIN"],
                bg=settings.THEME["SURFACE"]
            ).grid(row=idx, column=0, sticky="w", pady=6, padx=(0, 14))

            ent = ttk.Entry(form, width=30, show="•" if is_secret else "", font=(settings.THEME["FONT_FAMILY"], 10))
            ent.grid(row=idx, column=1, sticky="ew", pady=6)
            self.entries[key] = ent

        self.entries["ent_full_name"].focus_set()
        self.entries["ent_confirm"].bind("<Return>", lambda _: self._handle_create_admin())

        self.var_save_login = tk.BooleanVar(value=True)
        tk.Checkbutton(
            card,
            text="Remember login on this workstation (no need to re-enter credentials)",
            variable=self.var_save_login,
            font=(settings.THEME["FONT_FAMILY"], 8),
            fg=settings.THEME["TEXT_MAIN"],
            bg=settings.THEME["SURFACE"],
            activebackground=settings.THEME["SURFACE"]
        ).pack(anchor="w", pady=(8, 0))

        self.lbl_error = tk.Label(
            card,
            text="",
            font=(settings.THEME["FONT_FAMILY"], 9),
            fg=settings.THEME["DANGER"],
            bg=settings.THEME["SURFACE"],
            wraplength=380
        )
        self.lbl_error.pack(fill=tk.X, pady=(8, 6))

        tk.Button(
            card,
            text="Create Administrator & Launch System",
            font=(settings.THEME["FONT_FAMILY"], 10, "bold"),
            bg=settings.THEME["PRIMARY"],
            fg=settings.THEME["TEXT_LIGHT"],
            activebackground=settings.THEME["PRIMARY_HOVER"],
            activeforeground=settings.THEME["TEXT_LIGHT"],
            relief=tk.FLAT,
            cursor="hand2",
            pady=9,
            command=self._handle_create_admin
        ).pack(fill=tk.X, pady=(6, 6))

        tk.Label(
            card,
            text="Create Pharmacist and Cashier accounts under User Accounts; their logins save automatically too.",
            font=(settings.THEME["FONT_FAMILY"], 8),
            fg=settings.THEME["TEXT_MUTED"],
            bg=settings.THEME["SURFACE"]
        ).pack()

    def _handle_create_admin(self) -> None:
        """Validates form inputs, creates the primary Admin, and logs in."""
        full_name = self.entries["ent_full_name"].get().strip()
        username = self.entries["ent_username"].get().strip()
        password = self.entries["ent_password"].get().strip()
        confirm = self.entries["ent_confirm"].get().strip()
        email = self.entries["ent_email"].get().strip() or None
        phone = self.entries["ent_phone"].get().strip() or None
        save_flag = bool(self.var_save_login.get())

        if password != confirm:
            self.lbl_error.config(text="Passwords do not match. Please verify both password fields.")
            return

        ok, msg = auth_service.create_user(
            username=username,
            password=password,
            full_name=full_name,
            role=settings.ROLE_ADMIN,
            email=email,
            phone=phone,
            save_quick_login=save_flag,
            auto_login=save_flag
        )
        if not ok:
            self.lbl_error.config(text=msg)
            return

        logged_in, user, login_msg = auth_service.login(username, password, remember=save_flag)
        if logged_in and user:
            messagebox.showinfo(
                "Setup Complete",
                f"Administrator account '{user.full_name}' created and saved.\nWelcome to {settings.APP_NAME}!"
            )
            self.on_setup_complete(user)
        else:
            self.lbl_error.config(text=login_msg)
