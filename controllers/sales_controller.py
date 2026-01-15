# Controller for salesperson features: product updates, reports, top-sellers

from dao.products_dao import ProductsDAO
from dao.analytics_dao import AnalyticsDAO
from controllers.main_controller import Main_Controller

class SalesController:
 
    def __init__(self, session, view):
        # We store session and view to interact with UI and record actions
        self.session = session
        self.view = view
        # We use DAOs to fetch products and analytics data
        self.products = ProductsDAO()
        self.analytics = AnalyticsDAO()
        self.logic = Main_Controller()

    def logout(self):
        # We close the current UI and return to the login screen
        from gui.login_view import LoginView
        self.view.frame.destroy()
        self.session.end()
        LoginView(self.view.root, self.session)

    def open_product_editor(self, pid):
        # Open a small editor dialog to change price and stock for product pid
        import tkinter as tk
        from tkinter import messagebox, simpledialog
        # We fetch the product record; if missing, show an error and stop
        prod = self.products.get_product_by_pid(pid)
        if not prod:
            messagebox.showerror("Invalid Product ID", f"Product with ID {pid} does not exist.")
            return

        # Build a simple dialog showing current values and editable fields
        # We open a small window attached to the main view for editing
        dlg = tk.Toplevel(self.view.frame)
        dlg.title(f"Edit Product {pid}")
        tk.Label(dlg, text=f"Name: {prod['name']}").pack()
        tk.Label(dlg, text=f"Category: {prod['category']}").pack()
        # We keep the current values in StringVar so the Entry fields start filled.
        price_var = tk.StringVar(value=str(prod['price']))        # current price
        stock_var = tk.StringVar(value=str(prod['stock_count']))  # current stock
        tk.Label(dlg, text="Price:").pack()
        # We let the user type a new price here
        price_entry = tk.Entry(dlg, textvariable=price_var)
        price_entry.pack()
        tk.Label(dlg, text="Stock count:").pack()
        # We let the user type a new stock count here
        stock_entry = tk.Entry(dlg, textvariable=stock_var)
        stock_entry.pack()

        # We define a commit method to be called when the user clicks Save
        def commit():
            # We read the text fields and validate them before saving
            price_str = price_var.get().strip()
            stock_str = stock_var.get().strip()

            if not price_str:
                messagebox.showerror("Error", "Price cannot be empty.")
                return
            if not stock_str:
                messagebox.showerror("Error", "Stock count cannot be empty.")
                return

            try:
                # Convert to numeric types and reject negatives
                price = float(price_str)
                stock = int(stock_str)
                if price < 0 or stock < 0:
                    raise ValueError("Negative not allowed")
            except ValueError as e:
                # We show a helpful message if parsing fails
                messagebox.showerror("Invalid", "Price must be a valid number and stock must be a valid integer. Negative values are not allowed.")
                return
            except Exception as e:
                # Fallback for any other unexpected error during validation
                messagebox.showerror("Invalid", "Price or stock invalid.")
                return
            # If validation passed, update the DAO and close the dialog
            self.products.update_price_stock(pid, price, stock)
            messagebox.showinfo("Updated", "Product updated.")
            dlg.destroy()

        # We show Save and Cancel buttons
        tk.Button(dlg, text="Save", command=commit).pack()
        tk.Button(dlg, text="Cancel", command=dlg.destroy).pack()

    def weekly_report(self):
        # We ask analytics for the last 7 days report and display it in a text dialog
        report = self.analytics.weekly_sales_report()
        import tkinter as tk
        dlg = tk.Toplevel(self.view.frame)
        dlg.title("Weekly Sales Report")
        text = tk.Text(dlg, width=80, height=20)

        # We format a simple vertical list so it's easy to read.
        text.insert("end", "Weekly Sales Report (Last 7 Days)\n")
        text.insert("end", "=" * 40 + "\n\n")
        text.insert("end", f"Number of distinct orders: {report['orders']}\n\n")
        text.insert("end", f"Distinct products sold: {report['products_sold']}\n\n")
        text.insert("end", f"Distinct customers with purchases: {report['customers']}\n\n")
        text.insert("end", f"Average amount spent per customer: ${report['avg_per_customer']:.2f}\n\n")
        text.insert("end", f"Total sales amount: ${report['total_sales']:.2f}\n")

        # We make the text read-only and show it.
        text.config(state="disabled")
        text.pack()

    # We show the top 3 products by orders and by views
    def top_sellers(self):
        # We get top items by orders and by views, then display both lists.
        top_orders = self.analytics.top_by_orders(limit=3)
        top_views = self.analytics.top_by_views(limit=3)

        import tkinter as tk
        dlg = tk.Toplevel(self.view.frame)
        dlg.title("Top Selling / Viewed")
        text = tk.Text(dlg, width=80, height=20)
        text.insert("end", "Top by Orders:\n")
        for r in top_orders:
            # Each r is expected to be a readable tuple/dict from DAO; we just print it.
            text.insert("end", f"{r}\n")
        text.insert("end", "\nTop by Views:\n")
        for r in top_views:
            text.insert("end", f"{r}\n")
        text.config(state="disabled")
        text.pack()