# High-level implementation of customer actions, connects customer GUI to DAOs and services

from datetime import datetime
from dao.db_conn import DBConn
from dao.orders_dao import OrdersDAO
from dao.products_dao import ProductsDAO
from controllers.main_controller import Main_Controller

# Page size for the product search results
PAGE_SIZE = 5

class CustomerController:
   
    # Initialize the controller with the session and view, and the DAOs and services
    def __init__(self, session, view):
        # We keep the user's session and view so we can update UI and record actions
        self.session = session
        self.view = view
        # We create DAO instances to read products and orders
        self.orders = OrdersDAO()
        self.products = ProductsDAO()
        # We give Main_Controller a DB connection so it can perform operations
        self.logic = Main_Controller(DBConn.get_conn())

        # These variables help us remember what the user searched for and which page they're viewing
        # Store the last search query so we can remember what products were searched
        self._last_query = None
        # Store all the search results so we can show them in chunks (pages) later
        self._last_results = []
        # We track which page the user is on; 0 means the first page
        self._page = 0

        # Connect the Previous/Next buttons in the view to our controller methods
        # When user clicks "Previous" button, call the prev_page method to show the previous page
        self.view.results.on_prev = self.prev_page
        # When user clicks "Next" button, call the next_page method to show the next page
        self.view.results.on_next = self.next_page

    # Search for products based on the user's query
    def search_products(self, raw_query):
        # We split the raw text into simple keywords to pass to the DAO
        keywords = [k.strip() for k in raw_query.split() if k.strip()]
        # Record the search in the database to track which products were searched for
        self.products.record_search(self.session.cid, self.session.session_no, raw_query)
        # We ask the DAO to find products that match the keywords
        results = self.products.search_by_keywords(keywords)
        # We store the results so paging uses the same list
        self._last_results = results
        # We reset to the first page when a new search happens
        self._page = 0
        # We render the first page of results into the view
        self._render_page()

    # Render a specific page of results
    def _render_page(self):
        # Figure out where to start showing products - if I'm on page 0, start at 0; if page 1, start at 5 (PAGE_SIZE), etc
        start = self._page * PAGE_SIZE
        # We slice the results to only include items for this page
        page_items = self._last_results[start:start + PAGE_SIZE]
        # We compute the total number of pages (rounding up)
        total_pages = (len(self._last_results) + PAGE_SIZE - 1) // PAGE_SIZE
        # We tell the view to display the page items and page numbers
        self.view.show_products_page(page_items, self._page, max(total_pages, 1))

    # Show the next page of results
    def next_page(self):
        # We recompute total pages and only move forward if not on the last page.
        total_pages = (len(self._last_results) + PAGE_SIZE - 1) // PAGE_SIZE
        # If the current page is not the last page, increment the page counter and render the next page
        if self._page < total_pages - 1:
            # We advance the page index and render the new page
            self._page += 1
            # Render the next page of results
            self._render_page()

    # Show the previous page of results
    def prev_page(self):
        # If I'm not already on the first page, go back one page
        if self._page > 0:
            # We decrement the page index and render the page
            self._page -= 1
            # Render the previous page of results
            self._render_page()

    # Opens the details of a product
    def open_product_detail(self, idx_or_pid):
        # We get the pid of the product to show details
        try:
            # If an index was passed, translate it to the pid from our last results
            if isinstance(idx_or_pid, int):
                pid = self._last_results[self._page * PAGE_SIZE + idx_or_pid]['pid']
            else:
                # If a pid was passed directly, use it as-is
                pid = idx_or_pid
        except Exception as e:
            # We show an error if mapping fails (e.g., out-of-range)
            self.view.show_error("Could not find product selected.")
            return

        # We fetch the full product record from the DAO by pid
        prod = self.products.get_product_by_pid(pid)
        if not prod:
            # If the product doesn't exist, show an error
            self.view.show_error("Product not found.")
            return

        # Record that this customer viewed the product
        self.products.record_view(self.session.cid, self.session.session_no, pid)

        # Open a simple dialog showing details and Add to Cart option
        import tkinter as tk
        from tkinter import simpledialog, messagebox
        root = self.view.frame
        # We create a small top-level dialog to show product info
        dlg = tk.Toplevel(root)
        dlg.title(f"Product {pid}")
        # We display a few key fields so the user can decide to add to cart
        tk.Label(dlg, text=f"Name: {prod['name']}").pack()
        tk.Label(dlg, text=f"Category: {prod['category']}").pack()
        tk.Label(dlg, text=f"Price: ${prod['price']}").pack()
        tk.Label(dlg, text=f"Stock: {prod['stock_count']}").pack()
        tk.Label(dlg, text=f"Descr: {prod['descr']}").pack()

        # We define a method to be called when the user clicks "Add to Cart"
        def add_to_cart():
            # We prevent adding if stock is zero or negative
            if prod['stock_count'] <= 0:
                messagebox.showerror("Error", "Product out of stock.")
                return
            # We call business logic to add one unit to the customer's cart
            self.logic.add_to_cart(self.session.cid, self.session.session_no, pid, 1)
            # We inform the user and close the dialog
            messagebox.showinfo("Added", "Product added to cart.")
            dlg.destroy()

        # Buttons to add the item or close the dialog
        tk.Button(dlg, text="Add to Cart (qty=1)", command=add_to_cart).pack()
        tk.Button(dlg, text="Close", command=dlg.destroy).pack()

    def open_cart(self):
        # We open the cart GUI via business logic
        self.logic.open_cart_gui(self.session)

    def open_orders(self):
        # We load orders for this customer to show them
        orders = self.orders.get_orders_for_customer(self.session.cid)
        # Business logic will display the orders dialog
        self.logic.show_orders_dialog(self.session, orders)

    def logout(self):
        # Clear the cart for this customer and session before ending the session
        # This ensures cart items are removed on logout, regardless of whether checkout occurred
        self.logic.clear_cart(self.session.cid, self.session.session_no)
        # End the session and return the user to the login screen
        from gui.login_view import LoginView
        # Close the current view window
        self.view.frame.destroy()
        # Mark the session ended
        self.session.end()
        # Open the login view so another user can sign in
        LoginView(self.view.root, self.session)