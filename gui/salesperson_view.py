# Salesperson GUI with options for product update, weekly report, and top-sellers


import tkinter as tk
import tkinter.simpledialog
from controllers.sales_controller import SalesController
from gui.widgets import LabeledEntry

class SalespersonView:
    def __init__(self, root, session):
        self.root = root
        self.session = session
        # Create controller which handles the actions for this view
        # We pass self so the controller can call back to show dialogs if needed
        self.controller = SalesController(session, self)

        self.frame = tk.Frame(root, padx=10, pady=10)
        self.frame.pack(fill="both", expand=True)

        tk.Label(self.frame, text=f"Salesperson Menu - {session.uid}").pack()

        # Actions
        action_frame = tk.Frame(self.frame)
        action_frame.pack(pady=6)
        # Buttons delegate actions to local callbacks which call the controller
        tk.Button(action_frame, text="Find/Update Product", command=self.open_update_product).grid(row=0, column=0, padx=4)
        tk.Button(action_frame, text="Weekly Sales Report", command=self.controller.weekly_report).grid(row=0, column=1, padx=4)
        tk.Button(action_frame, text="Top-selling Products", command=self.controller.top_sellers).grid(row=0, column=2, padx=4)
        tk.Button(action_frame, text="Logout", command=self.controller.logout).grid(row=0, column=3, padx=4)

    def open_update_product(self):
        # Ask the user for a product id (PID). The dialog returns None if cancelled.
        # Import simpledialog locally and use it to ask the user for input
        from tkinter import messagebox, simpledialog
        pid = simpledialog.askstring("Product ID", "Enter product id (pid):")
        if pid is None:
            return  # user cancelled the dialog

        # Reject empty input (only whitespace)
        if not pid or not pid.strip():
            messagebox.showerror("Invalid Product ID", "Product ID cannot be empty.")
            return

        # Convert to integer and handle non-numeric input
        try:
            pid_int = int(pid)
        except ValueError:
            messagebox.showerror("Invalid Product ID", "Product ID must be a valid number (no characters allowed).")
            return

        # Reject negative ids since PIDs should be non-negative
        if pid_int < 0:
            messagebox.showerror("Invalid Product ID", "Product ID cannot be negative.")
            return

        # Ask controller to open the editor for this PID (controller checks existence)
        self.controller.open_product_editor(pid_int)