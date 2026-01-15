# Customer GUI: search box, results listing with Prev/Next, cart and orders buttons.
# Each action delegates to customer_controller.

import tkinter as tk
from tkinter import messagebox
from gui.widgets import LabeledEntry, PagedListFrame
from controllers.customer_controller import CustomerController

class CustomerView:
    def __init__(self, root, session):
        self.root = root
        self.session = session

        # Main container frame for the customer UI
        self.frame = tk.Frame(root, padx=8, pady=8)
        self.frame.pack(fill="both", expand=True)

        header = tk.Label(self.frame, text=f"Customer Menu - {session.cid}")
        header.pack()

        # Search bar (LabeledEntry is a small helper widget)
        search_frame = tk.Frame(self.frame)
        search_frame.pack(fill="x")
        self.search_entry = LabeledEntry(search_frame, "Search keywords:", 0)
        tk.Button(search_frame, text="Search", command=self.on_search).grid(row=0, column=2)

        # Results area (PagedListFrame wraps a listbox and paging controls)
        # on_select is called when the user chooses an item; it may pass an index
        # or a pid depending on the widget, so the controller handles both.
        self.results = PagedListFrame(self.frame, on_select=self.on_select_product)
        self.results.pack(fill="both", expand=True)

        # Bottom buttons
        btn_frame = tk.Frame(self.frame)
        btn_frame.pack(fill="x", pady=6)

        # Create controller after UI components are set up so it can reference them
        self.controller = CustomerController(session, self)

        tk.Button(btn_frame, text="View Cart", command=self.controller.open_cart).grid(row=0, column=0)
        tk.Button(btn_frame, text="My Orders", command=self.controller.open_orders).grid(row=0, column=1)
        tk.Button(btn_frame, text="Logout", command=self.controller.logout).grid(row=0, column=2)

    def on_search(self):
        # Read the search box and tell the controller to run the search
        query = self.search_entry.get()
        self.controller.search_products(query)

    def on_select_product(self, pid):
        # Forward selection to controller; pid may be an index or a product id
        self.controller.open_product_detail(pid)

    # Methods the controller calls to update UI:
    def show_products_page(self, items, page, total_pages):
        """Display a page of product items.

        items: list of dicts {pid, name, category, price, stock_count, descr}
        """
        # We format each product into a short single-line string for the listbox
        display_rows = [
            f"{p['pid']} | {p['name']} | {p['category']} | ${p['price']} | stock:{p['stock_count']}"
            for p in items
        ]
        self.results.update(display_rows, page, total_pages)

    def show_error(self, msg):
        # Small helper to show an error dialog
        messagebox.showerror("Error", msg)