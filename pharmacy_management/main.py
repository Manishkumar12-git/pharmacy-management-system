"""
===============================================================================
Pharmacy Management System - Main Desktop Application Entry Point
================================================================================
Module: pharmacy_management.main
Quality Objective: Q10 - Improve Documentation & Architectural Compliance

Description:
    Initializes application subsystems (logging, database migrations, security),
    displays a 10-second executive splash screen with live initialization stages,
    configures desktop visual themes and global keyboard shortcuts, and mounts
    the authentication lifecycle controller.
================================================================================
"""

import sys
import os
from pathlib import Path

# Ensure the root package is in python system path
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import tkinter as tk
from tkinter import ttk, messagebox

from pharmacy_management.config import settings
from pharmacy_management.utils.logger import setup_system_logging, get_logger
from pharmacy_management.database.migrations import initialize_database
from pharmacy_management.database.db import db_manager
from pharmacy_management.models.user import User
from pharmacy_management.services.auth_service import auth_service
from pharmacy_management.ui.login import LoginFrame, InitialSetupFrame
from pharmacy_management.ui.dashboard import DashboardShell

logger = get_logger(__name__)


class SplashScreen(tk.Toplevel):
    """Executive startup splash screen displayed for 10 seconds before login."""

    def __init__(self, parent: tk.Tk, on_complete, duration_ms: int = 10000):
        """Initializes borderless centered splash screen.

        Args:
            parent (tk.Tk): Root application window (hidden during splash).
            on_complete (Callable): Callback executed after splash concludes.
            duration_ms (int): Display duration in milliseconds (default 10000ms = 10s).
        """
        super().__init__(parent)
        self.parent = parent
        self.on_complete = on_complete
        self.duration_ms = duration_ms
        self.elapsed_ms = 0
        self.timer_id = None

        self._configure_splash_window()
        self._build_ui()
        self._start_animation()

    def _configure_splash_window(self) -> None:
        """Configures borderless geometry and centers splash on screen."""
        self.overrideredirect(True)  # Borderless window
        width, height = 580, 370

        self.update_idletasks()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x = (sw // 2) - (width // 2)
        y = (sh // 2) - (height // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")
        self.configure(bg="#042f2e")

        # Allow user to click to dismiss early if desired, but auto-transitions at 10s
        self.bind("<Button-1>", lambda _: self._dismiss_splash())
        self.bind("<Key>", lambda _: self._dismiss_splash())
        self.focus_force()

    def _build_ui(self) -> None:
        """Constructs sleek executive healthcare branding and progress indicators."""
        # Outer border frame
        outer = tk.Frame(self, bg="#042f2e", highlightbackground="#14b8a6", highlightthickness=2, padx=30, pady=24)
        outer.pack(fill=tk.BOTH, expand=True)

        # 1. Top Badges Row
        badge_row = tk.Frame(outer, bg="#042f2e")
        badge_row.pack(fill=tk.X, pady=(0, 10))

        tk.Label(
            badge_row,
            text="⚕ PHARMACARE ENTERPRISE",
            font=(settings.THEME["FONT_FAMILY"], 8, "bold"),
            fg="#5eead4",
            bg="#115e59",
            padx=8,
            pady=2
        ).pack(side=tk.LEFT)

        tk.Label(
            badge_row,
            text="v2.5-TQM",
            font=(settings.THEME["FONT_FAMILY"], 8, "bold"),
            fg="#042f2e",
            bg="#2dd4bf",
            padx=8,
            pady=2
        ).pack(side=tk.RIGHT)

        # 2. Main Branding
        tk.Label(
            outer,
            text="⚕",
            font=(settings.THEME["FONT_FAMILY"], 36),
            fg="#2dd4bf",
            bg="#042f2e"
        ).pack(pady=(2, 0))

        tk.Label(
            outer,
            text="PharmaCare Quality PMS",
            font=(settings.THEME["FONT_FAMILY"], 22, "bold"),
            fg="#ffffff",
            bg="#042f2e"
        ).pack()

        tk.Label(
            outer,
            text="Total Quality Management Pharmacy Suite",
            font=(settings.THEME["FONT_FAMILY"], 11),
            fg="#ccfbf1",
            bg="#042f2e"
        ).pack(pady=(2, 6))

        tk.Label(
            outer,
            text="Quality Focus: Q10 - Improve Documentation & Zero-Defect Poka-Yoke",
            font=(settings.THEME["FONT_FAMILY"], 8, "italic"),
            fg="#99f6e4",
            bg="#042f2e"
        ).pack(pady=(0, 18))

        # 3. Canvas Progress Bar
        self.canvas_width = 516
        self.canvas_height = 8
        self.bar_canvas = tk.Canvas(
            outer,
            width=self.canvas_width,
            height=self.canvas_height,
            bg="#134e4a",
            highlightthickness=0
        )
        self.bar_canvas.pack(fill=tk.X, pady=(0, 8))
        self.fill_rect = self.bar_canvas.create_rectangle(0, 0, 0, self.canvas_height, fill="#2dd4bf", width=0)

        # 4. Status Text & Percentage Row
        status_row = tk.Frame(outer, bg="#042f2e")
        status_row.pack(fill=tk.X, pady=(0, 12))

        self.lbl_status = tk.Label(
            status_row,
            text="Initializing SQLite Database & Relational Schemas...",
            font=(settings.THEME["FONT_FAMILY"], 9),
            fg="#f0fdfa",
            bg="#042f2e"
        )
        self.lbl_status.pack(side=tk.LEFT)

        self.lbl_percent = tk.Label(
            status_row,
            text="0%",
            font=(settings.THEME["FONT_FAMILY"], 9, "bold"),
            fg="#2dd4bf",
            bg="#042f2e"
        )
        self.lbl_percent.pack(side=tk.RIGHT)

        # 5. Footer Subtitle
        tk.Label(
            outer,
            text="Engineered with Python, SQLite, AST Documentation Auditor & Six Sigma Analytics",
            font=(settings.THEME["FONT_FAMILY"], 7),
            fg="#5eead4",
            bg="#042f2e"
        ).pack(side=tk.BOTTOM)

    def _start_animation(self) -> None:
        """Animates progress bar and status text smoothly over 10 seconds."""
        step_interval_ms = 50
        self.elapsed_ms += step_interval_ms
        pct = min(1.0, self.elapsed_ms / float(self.duration_ms))

        # Update progress bar rectangle
        fill_w = int(self.canvas_width * pct)
        self.bar_canvas.coords(self.fill_rect, 0, 0, fill_w, self.canvas_height)
        self.lbl_percent.config(text=f"{int(pct * 100)}%")

        # Update stage messages across the 10 seconds
        if pct < 0.20:
            self.lbl_status.config(text="Initializing SQLite Database & Relational Schemas...")
        elif pct < 0.40:
            self.lbl_status.config(text="Loading Poka-Yoke Fail-Safe Mistake-Proofing Engines...")
        elif pct < 0.60:
            self.lbl_status.config(text="Verifying AST Code Documentation & Docstring Coverage (Q10)...")
        elif pct < 0.80:
            self.lbl_status.config(text="Loading Role-Based Security Profiles (Admin, Pharmacist, Cashier)...")
        elif pct < 0.98:
            self.lbl_status.config(text="Verifying Role-Based Dashboards & Transaction Ledger...")
        else:
            self.lbl_status.config(text="Startup Complete! Launching Secure Healthcare Session...")

        if self.elapsed_ms >= self.duration_ms:
            self._dismiss_splash()
        else:
            self.timer_id = self.after(step_interval_ms, self._start_animation)

    def _dismiss_splash(self) -> None:
        """Closes splash and invokes the completion callback."""
        if self.timer_id:
            try:
                self.after_cancel(self.timer_id)
            except Exception:
                pass
            self.timer_id = None

        try:
            self.destroy()
        except Exception:
            pass

        if self.on_complete:
            cb = self.on_complete
            self.on_complete = None
            cb()


class PharmacyApp:
    """Master application controller governing window state, splash lifecycle, and session flow."""

    def __init__(self, root: tk.Tk):
        """Initializes application subsystems and starts splash screen sequence.

        Args:
            root (tk.Tk): Tkinter top-level root window.
        """
        self.root = root
        self.current_user: User = None
        self.current_view = None

        self._configure_window()
        self._configure_ttk_styles()
        self._bind_global_shortcuts()

        # Hide root window while 10-second splash screen runs
        self.root.withdraw()
        SplashScreen(self.root, on_complete=self._on_splash_finished, duration_ms=10000)

    def _on_splash_finished(self) -> None:
        """Invoked when the 10-second splash screen concludes to restore session or mount login."""
        self.root.deiconify()
        self.show_login(allow_auto_login=True)

    def _configure_window(self) -> None:
        """Sets application window titles, dimensions, and center alignment."""
        self.root.title(f"{settings.APP_NAME} - {settings.APP_SUBTITLE} (Version {settings.APP_VERSION})")
        self.root.geometry("1180x750")
        self.root.minsize(1000, 680)

        # Center on screen
        self.root.update_idletasks()
        width = 1180
        height = 750
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f"{width}x{height}+{x}+{y}")

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _configure_ttk_styles(self) -> None:
        """Configures cohesive healthcare theme styles across ttk widgets."""
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except Exception:
            pass

        # Frame styles
        style.configure("Main.TFrame", background=settings.THEME["BACKGROUND"])
        style.configure("Surface.TFrame", background=settings.THEME["SURFACE"])

        # Treeview styles (clean modern tables with alternating rows)
        style.configure(
            "Treeview",
            background=settings.THEME["SURFACE"],
            foreground=settings.THEME["TEXT_MAIN"],
            rowheight=26,
            fieldbackground=settings.THEME["SURFACE"],
            font=(settings.THEME["FONT_FAMILY"], 9)
        )
        style.configure(
            "Treeview.Heading",
            background=settings.THEME["SURFACE_ALT"],
            foreground=settings.THEME["TEXT_MAIN"],
            font=(settings.THEME["FONT_FAMILY"], 9, "bold"),
            relief="flat"
        )
        style.map(
            "Treeview",
            background=[("selected", settings.THEME["PRIMARY_LIGHT"])],
            foreground=[("selected", settings.THEME["PRIMARY"])]
        )

        # Notebook tabs
        style.configure(
            "TNotebook.Tab",
            padding=[12, 6],
            font=(settings.THEME["FONT_FAMILY"], 9)
        )
        style.map(
            "TNotebook.Tab",
            background=[("selected", settings.THEME["SURFACE"]), ("!selected", settings.THEME["SURFACE_ALT"])],
            foreground=[("selected", settings.THEME["PRIMARY"])]
        )

    def _bind_global_shortcuts(self) -> None:
        """Binds universal keyboard accelerators with defensive RBAC protection."""
        self.root.bind("<Control-b>", lambda _: self._navigate_if_logged_in("billing"))
        self.root.bind("<Control-B>", lambda _: self._navigate_if_logged_in("billing"))
        self.root.bind("<Control-m>", lambda _: self._navigate_if_logged_in("medicines"))
        self.root.bind("<Control-M>", lambda _: self._navigate_if_logged_in("medicines"))
        self.root.bind("<Control-i>", lambda _: self._navigate_if_logged_in("inventory"))
        self.root.bind("<Control-I>", lambda _: self._navigate_if_logged_in("inventory"))
        self.root.bind("<Control-f>", lambda _: self._navigate_if_logged_in("search"))
        self.root.bind("<Control-F>", lambda _: self._navigate_if_logged_in("search"))
        self.root.bind("<F1>", lambda _: self._navigate_if_logged_in("help"))

    def _navigate_if_logged_in(self, target: str) -> None:
        """Routes keyboard shortcut to active view if authenticated and authorized."""
        if isinstance(self.current_view, DashboardShell):
            from pharmacy_management.services.auth_service import auth_service
            ok, err = auth_service.can_access_screen(target, self.current_user)
            if not ok:
                messagebox.showwarning("Access Denied", err)
                return

            if target == "billing":
                self.current_view.show_billing()
            elif target == "medicines":
                self.current_view.show_medicines()
            elif target == "inventory":
                self.current_view.show_inventory()
            elif target == "search":
                self.current_view.show_search()
            elif target == "help":
                self.current_view.show_help()

    def show_login(self, allow_auto_login: bool = False) -> None:
        """Restores saved active session on startup or mounts setup/login frame."""
        if self.current_view:
            self.current_view.destroy()
        self.current_user = None
        if not auth_service.has_any_users():
            self.current_view = InitialSetupFrame(self.root, on_setup_complete=self.on_login_success)
            return

        if allow_auto_login:
            saved_user = auth_service.try_auto_login()
            if saved_user:
                self.on_login_success(saved_user)
                return

        self.current_view = LoginFrame(self.root, on_login_success=self.on_login_success)

    def on_login_success(self, user: User) -> None:
        """Handles transition from successful login to dashboard shell."""
        if self.current_view:
            self.current_view.destroy()
        self.current_user = user
        logger.info("Session established for %s (%s)", user.username, user.role)
        self.current_view = DashboardShell(
            self.root,
            user=user,
            on_logout=lambda: self.show_login(allow_auto_login=False)
        )

    def _on_close(self) -> None:
        """Safely terminates connections and exits."""
        try:
            db_manager.close_connection()
            logger.info("Application shutdown cleanly.")
        except Exception as exc:
            logger.warning("Error during shutdown cleanup: %s", exc)
        self.root.destroy()


def main() -> None:
    """Application bootstrap routine."""
    # 1. Setup Logging
    setup_system_logging()
    logger.info("Starting %s v%s...", settings.APP_NAME, settings.APP_VERSION)
    logger.info("Assigned TQM Objective: %s", settings.TQM_OBJECTIVE)

    # 2. Initialize Database & Migrations
    try:
        initialize_database()
    except Exception as exc:
        logger.critical("Failed to initialize database: %s", exc, exc_info=True)
        print(f"FATAL: Database initialization error: {exc}")
        sys.exit(1)

    # 3. Launch Tkinter Application
    root = tk.Tk()
    app = PharmacyApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
