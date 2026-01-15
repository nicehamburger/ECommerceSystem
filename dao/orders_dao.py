from dao.db_conn import DBConn
from datetime import datetime

class OrdersDAO:
    def __init__(self, conn=None):
        self.conn = conn or DBConn.get_conn()

    def get_orders_for_customer(self, cid):
        # Get all orders for a customer with total amount, ordered by date in descending order
        # We use COALESCE to handle orders that have no items - if SUM returns null, we use 0 instead
        # This prevents errors when an order has no orderlines yet
        q = """
        SELECT o.ono, o.cid, o.sessionNo, o.odate, o.shipping_address, 
               COALESCE(SUM(ol.qty * ol.uprice), 0) AS total
        FROM orders o
        LEFT JOIN orderlines ol ON o.ono = ol.ono
        WHERE o.cid = ?
        GROUP BY o.ono, o.cid, o.sessionNo, o.odate, o.shipping_address
        ORDER BY o.odate DESC
        """
        # We use LEFT JOIN so we include orders even if they have no items yet
        cur = self.conn.cursor()
        cur.execute(q, (cid,))
        # We convert each row to a dictionary so we can access columns by name
        return [dict(r) for r in cur.fetchall()]

    def get_order_header(self, ono, cid):
        # Get order header information (order number, date, shipping address)
        # We always require cid to validate that the order belongs to that customer
        q = "SELECT ono, odate, shipping_address FROM orders WHERE ono = ? AND cid = ?"
        cur = self.conn.cursor()
        cur.execute(q, (ono, cid))
        return cur.fetchone()
    
    def get_order_lines(self, ono, cid):
        # Get all order lines for an order, ordered by line number
        # We JOIN orderlines with products to get product names and categories
        # We also JOIN with orders to check the customer ID
        q = """
        SELECT ol.lineNo, ol.pid, ol.qty, ol.uprice, p.name, p.category
        FROM orderlines ol 
        JOIN products p ON ol.pid = p.pid
        JOIN orders o ON ol.ono = o.ono
        WHERE ol.ono = ? AND o.cid = ?
        ORDER BY ol.lineNo
        """
        cur = self.conn.cursor()
        cur.execute(q, (ono, cid))
        # We convert each row to a dictionary and return them all
        return [dict(r) for r in cur.fetchall()]

    def insert_order(self, cid, session_no, shipping_address, cart_items):
        """
        cart_items: list of dicts {pid, qty, price_at_checkout}
        Performs insert into orders and orderlines and returns new ono.
        """
        cur = self.conn.cursor()
        # We need to generate a new order number that doesn't exist yet
        # We use MAX(ono) to find the highest order number, then add 1 to it
        # COALESCE handles the case where there are no orders yet - if MAX returns null, we use 0
        cur.execute("SELECT COALESCE(MAX(ono), 0) + 1 AS next_ono FROM orders")
        ono = cur.fetchone()["next_ono"]
        # odate is stored as date only in format 'YYYY-MM-DD' (e.g., '2022-05-15')
        cur.execute(
            "INSERT INTO orders (ono, cid, sessionNo, odate, shipping_address) VALUES (?, ?, ?, ?, ?)",
            (ono, cid, session_no, datetime.utcnow().date().isoformat(), shipping_address),
        )
        line_no = 1
        # We loop through each item in the cart and insert it as an orderline
        for item in cart_items:
            # We insert each cart item as an orderline with the order number, line number, product ID, quantity, and price
            # We use the price from when they checked out (uprice) so the price doesn't change if product prices change later
            cur.execute("INSERT INTO orderlines (ono, lineNo, pid, qty, uprice) VALUES (?, ?, ?, ?, ?)",
                        (ono, line_no, item['pid'], item['qty'], item['uprice']))
            # We increment the line number for the next item
            line_no += 1
        return ono
