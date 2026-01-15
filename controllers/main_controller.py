#Higher-level operations that need transactions: checkout, create orders, add to cart (if doing business checks).
#It uses dao modules for individual SQL operations.

from dao.db_conn import DBConn
from dao.products_dao import ProductsDAO
from dao.orders_dao import OrdersDAO
from dao.users_dao import UsersDAO
import sqlite3
from datetime import datetime

class Main_Controller:
    def __init__(self, conn=None):        
        self.conn = conn or DBConn.get_conn()
        # We share the same connection with all our DAOs so they can all participate in the same transactions
        # This is important for operations like checkout where we need to update multiple tables atomically
        self.products = ProductsDAO(self.conn)
        self.orders = OrdersDAO(self.conn)
        self.users = UsersDAO(self.conn)

    def add_to_cart(self, cid, session_no, pid, qty):
        cur = self.conn.cursor()
        # We check the stock count before adding to cart to make sure we have enough inventory
        cur.execute("SELECT stock_count FROM products WHERE pid = ?", (pid,))
        row = cur.fetchone()
        if not row:
            raise ValueError("Product not found")
        stock = row["stock_count"]
        # We validate that the quantity is positive - negative quantities don't make sense
        # In case customer tries to add a negative quantity
        if qty <= 0:
            raise ValueError("Quantity must be positive")
        # We check if the product is already in the cart for this customer and session
        # existing qty in cart
        cur.execute("SELECT qty FROM cart WHERE cid = ? AND sessionNo = ? AND pid = ?", (cid, session_no, pid))
        existing = cur.fetchone()
        # If the product is already in the cart, we add the new quantity to the existing quantity
        # If the product is already in the cart, add the existing quantity to the new quantity
        new_qty = qty + (existing["qty"] if existing else 0)
        # We check if the total quantity (existing + new) exceeds available stock
        if new_qty > stock:
            raise ValueError("Requested quantity exceeds stock")
        if existing:
            # If the product is already in the cart, we update the quantity instead of creating a duplicate entry
            cur.execute(
                "UPDATE cart SET qty = ? WHERE cid = ? AND sessionNo = ? AND pid = ?",
                (new_qty, cid, session_no, pid),
            )
        else:
            # If the product is not in the cart, add it
            cur.execute(
                "INSERT INTO cart (cid, sessionNo, pid, qty) VALUES (?, ?, ?, ?)",
                (cid, session_no, pid, qty),
            )
        self.conn.commit()
        return True

    def clear_cart(self, cid, session_no):
        """Clear all cart items for a specific customer and session."""
        cur = self.conn.cursor()
        # We delete all cart items for this customer and session
        cur.execute("DELETE FROM cart WHERE cid = ? AND sessionNo = ?", (cid, session_no))
        self.conn.commit()

    def place_order_from_cart(self, cid, session_no, shipping_address):
        conn = self.conn
        # We use a transaction to make sure all operations happen together or not at all
        # This is critical for checkout - if anything fails, we want to undo everything
        try:
            cur = conn.cursor()
            # We start a transaction with BEGIN so all operations are grouped together
            cur.execute("BEGIN")
            # We read the cart and join with products to get current prices and stock counts
            # This is important because prices might have changed since items were added to cart
            cur.execute(
                """
                SELECT c.pid, c.qty, p.price, p.stock_count
                FROM cart c JOIN products p ON c.pid = p.pid
                WHERE c.cid = ? AND c.sessionNo = ?
                """,
                (cid, session_no),
            )
            items = [dict(r) for r in cur.fetchall()]
            if not items:
                raise ValueError("Cart is empty")
            # We validate stock again right before checkout to make sure nothing changed
            # This prevents race conditions where someone else might have bought the last item
            # validate stock
            for it in items:
                # We check that quantities are positive - invalid data shouldn't get through
                if it["qty"] <= 0:
                    raise ValueError("Invalid cart quantity")
                # We check that we have enough stock for each item
                if it["qty"] > it["stock_count"]:
                    raise ValueError("Insufficient stock for a cart item")
            # We save the price at checkout time (uprice) so the price doesn't change later
            # build cart_items payload
            cart_items = [
                {"pid": it["pid"], "qty": it["qty"], "uprice": it["price"]}
                for it in items
            ]
            # We insert the order and orderlines using the DAO method
            # This creates the order record and all the orderline records
            ono = self.orders.insert_order(cid, session_no, shipping_address, cart_items)
            # We decrement the stock count for each product after creating the order
            # This ensures we only reduce stock if the order was successfully created
            for it in items:
                cur.execute(
                    "UPDATE products SET stock_count = stock_count - ? WHERE pid = ?",
                    (it["qty"], it["pid"]),
                )
            # We empty the cart after successfully creating the order
            # This prevents items from being ordered twice
            cur.execute("DELETE FROM cart WHERE cid = ? AND sessionNo = ?", (cid, session_no))
            # We commit all the changes together - order created, stock decremented, cart emptied
            # If any step failed, we would have rolled back earlier
            conn.commit()
            return ono
        except Exception:
            conn.rollback()
            raise

    # convenience UI helpers:
    def open_cart_gui(self, session):
        import tkinter as tk
        from tkinter import messagebox, simpledialog
        cur = self.conn.cursor()
        # We join cart with products to get product names, categories, and current prices
        cur.execute(
            """
            SELECT c.pid, p.name, p.category, c.qty, p.price, (c.qty * p.price) AS total
            FROM cart c JOIN products p ON c.pid = p.pid
            WHERE c.cid = ? AND c.sessionNo = ?
            ORDER BY p.name
            """,
            (session.cid, session.session_no),
        )
        rows = [dict(r) for r in cur.fetchall()]
        dlg = tk.Toplevel()
        dlg.title("Cart")
        text = tk.Text(dlg, width=80, height=20)
        # We calculate the grand total by summing all line totals
        total_sum = 0.0
        for r in rows:
            line_total = round(r['total'], 2)
            line = f"{r['pid']} | {r['name']} | qty={r['qty']} | ${r['price']:.2f} | line=${line_total:.2f}\n"
            text.insert("end", line)
            total_sum += r["total"]
        text.insert("end", f"\nTotal: ${total_sum:.2f}\n")
        # We disable the text widget so users can't edit it - it's just for display
        text.config(state="disabled")
        text.pack()

        def on_checkout():
            # ask for shipping address
            addr = simpledialog.askstring("Checkout", "Enter shipping address:")
            if addr is None:
                return  # user cancelled
            if not addr or not addr.strip():
                messagebox.showerror("Error", "Shipping address cannot be empty.")
                return
            # confirmation
            if not messagebox.askyesno("Confirm", "Place order?"):
                return
            try:
                # We call place_order_from_cart which handles the entire checkout transaction
                # This creates the order, decrements stock, and empties the cart atomically
                ono = self.place_order_from_cart(session.cid, session.session_no, addr)
                messagebox.showinfo("Order Placed", f"Order #{ono} created.")
                dlg.destroy()
            except Exception as e:
                messagebox.showerror("Error", str(e))

        def on_remove():
            pid = simpledialog.askstring("Remove", "Enter product id to remove:")
            if pid is None:
                return  # user cancelled
            if not pid or not pid.strip():
                messagebox.showerror("Error", "Product ID cannot be empty.")
                return
            # We validate that the product ID is a valid integer
            try:
                pid_int = int(pid)
            except ValueError:
                messagebox.showerror("Error", "Invalid product ID.")
                return
            # We check if the product actually exists in the cart before trying to remove it
            cur.execute("SELECT 1 FROM cart WHERE cid = ? AND sessionNo = ? AND pid = ?", (session.cid, session.session_no, pid_int))
            cart_item = cur.fetchone()
            if not cart_item:
                messagebox.showerror("Error", "Product is not in cart.")
                return
            # We delete the item from the cart
            cur.execute("DELETE FROM cart WHERE cid = ? AND sessionNo = ? AND pid = ?", (session.cid, session.session_no, pid_int))
            self.conn.commit()
            # We refresh the cart GUI to show the updated cart
            dlg.destroy()
            self.open_cart_gui(session)

        def on_update_qty():
            pid = simpledialog.askstring("Update Qty", "Enter product id:")
            if pid is None:
                return  # user cancelled
            # We validate that the product ID is not empty
            if not pid or not pid.strip():
                messagebox.showerror("Error", "Product ID cannot be empty.")
                return
            # We validate that the product ID is a valid integer
            # Validate product ID is valid integer 
            try:
                pid_int = int(pid)
            except ValueError:
                messagebox.showerror("Error", "Invalid product ID.") #Invalid character input
                return
            # We check if the product exists in the products table and get its stock count
            # check if product exists
            cur.execute("SELECT stock_count FROM products WHERE pid = ?", (pid_int,))
            r = cur.fetchone()
            if not r:
                messagebox.showerror("Error", "Product not found.") #Pid does not exist
                return
            
            # We check if the product actually exists in the cart before trying to update it
            # Check if product exists in cart
            cur.execute("SELECT 1 FROM cart WHERE cid = ? AND sessionNo = ? AND pid = ?", (session.cid, session.session_no, pid_int))
            cart_item = cur.fetchone()
            if not cart_item:
                messagebox.showerror("Error", "Product is not in cart.")
                return
            
            qty_str = simpledialog.askstring("Update Qty", "Enter new quantity:")
            if qty_str is None:
                return  # user cancelled
            # We validate that the quantity is not empty
            if not qty_str or not qty_str.strip():
                messagebox.showerror("Error", "Quantity cannot be empty.")
                return
            # We validate that the quantity is a valid non-negative integer
            try:
                qty = int(qty_str)
                if qty < 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror("Invalid", "Quantity must be a non-negative integer.")
                return
            # We check if the requested quantity exceeds available stock
            if qty > r["stock_count"]:
                messagebox.showerror("Stock", "Requested quantity exceeds stock")
                return
            
            # Now update the quantity
            # If the quantity is 0, we remove the item from the cart instead of updating it
            if qty == 0:
                cur.execute("DELETE FROM cart WHERE cid = ? AND sessionNo = ? AND pid = ?", (session.cid, session.session_no, pid_int))
            else:
                # Otherwise, we update the quantity to the new value
                cur.execute(
                    "UPDATE cart SET qty = ? WHERE cid = ? AND sessionNo = ? AND pid = ?",
                    (qty, session.cid, session.session_no, pid_int),
                )
            self.conn.commit()
            # We refresh the cart GUI to show the updated quantities
            dlg.destroy()
            self.open_cart_gui(session)

        btns = tk.Frame(dlg)
        btns.pack(pady=6)
        tk.Button(btns, text="Checkout", command=on_checkout).grid(row=0, column=0, padx=4)
        tk.Button(btns, text="Remove Item", command=on_remove).grid(row=0, column=1, padx=4)
        tk.Button(btns, text="Update Quantity", command=on_update_qty).grid(row=0, column=2, padx=4)
        tk.Button(btns, text="Close", command=dlg.destroy).grid(row=0, column=3, padx=4)

    def show_orders_dialog(self, session, orders):
        import tkinter as tk
        from tkinter import messagebox
        dlg = tk.Toplevel()
        dlg.title("My Orders")
        text = tk.Text(dlg, width=100, height=25)
        # We use simple pagination to show 5 orders per page
        # simple pagination 5 per page
        PAGE = 5
        def render(page=0):
            # We enable the text widget temporarily so we can update it
            text.config(state="normal")
            text.delete("1.0", "end")
            # We calculate which orders to show on this page
            start = page * PAGE
            # We get the subset of orders for this page (5 orders)
            subset = orders[start:start+PAGE]
            for o in subset:
                text.insert("end", f"Order #{o['ono']} | {o['odate']} | {o['shipping_address']} | Total: ${o['total']:.2f}\n")
            # We calculate the total number of pages needed using ceiling division: (total + page_size - 1) // page_size
            total_pages = (len(orders) + PAGE - 1) // PAGE
            # We update the navigation label to show current page and total pages
            nav_label.config(text=f"Page {page+1}/{max(total_pages,1)}")
            # We enable/disable navigation buttons based on whether we can go back or forward
            prev_btn.config(state=("normal" if page>0 else "disabled"))
            next_btn.config(state=("normal" if page < total_pages-1 else "disabled"))
            # We disable the text widget again so users can't edit it
            text.config(state="disabled")
            # We store the current page number in the dialog so navigation buttons can access it
            dlg._page = page

        text.pack()
        nav = tk.Frame(dlg)
        nav.pack()
        prev_btn = tk.Button(nav, text="Prev", command=lambda: render(dlg._page-1))
        prev_btn.pack(side="left")
        nav_label = tk.Label(nav, text="Page 1/1")
        nav_label.pack(side="left", padx=8)
        next_btn = tk.Button(nav, text="Next", command=lambda: render(dlg._page+1))
        next_btn.pack(side="left")

        def open_details():
            # ask for order number
            from tkinter import simpledialog
            ono = simpledialog.askinteger("Order #", "Enter order number:")
            if ono is None:
                return  # user cancelled
            if ono is not None and ono <= 0:
                messagebox.showerror("Invalid", "Order number must be a positive integer.")
                return
            # We get the order header and validate it belongs to this customer
            # Get order header - validate it belongs to this customer
            header = self.orders.get_order_header(ono, session.cid)
            if not header:
                messagebox.showerror("Not found", "Order not found")
                return
            # Get order lines - validate it belongs to this customer
            lines = self.orders.get_order_lines(ono, session.cid)
            if not lines:
                messagebox.showerror("Not found", "Order not found or has no lines")
                return
            # We create a new window to display the order details
            d2 = tk.Toplevel(dlg)
            d2.title(f"Order #{ono}")
            t2 = tk.Text(d2, width=100, height=25)
            t2.pack()
            # Display header information
            t2.insert("end", f"Order Number: {header['ono']}\n")
            t2.insert("end", f"Order Date: {header['odate']}\n")
            t2.insert("end", f"Shipping Address: {header['shipping_address']}\n")
            t2.insert("end", "\n")
            # Display order lines
            total = 0.0
            for ln in lines:
                # We calculate the line total (quantity * unit price) for each item
                line_total = ln['qty'] * ln['uprice']
                total += line_total
                t2.insert("end", f"{ln['lineNo']}. {ln['name']} ({ln['category']}) x {ln['qty']} @ ${ln['uprice']} = ${line_total:.2f}\n")
            t2.insert("end", f"\nGrand Total: ${total:.2f}\n")
            t2.config(state="disabled")

        btns = tk.Frame(dlg)
        btns.pack(pady=6)
        tk.Button(btns, text="View Details", command=open_details).grid(row=0, column=0, padx=4)
        tk.Button(btns, text="Close", command=dlg.destroy).grid(row=0, column=1, padx=4)

        render(0)

