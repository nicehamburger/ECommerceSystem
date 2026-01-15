from dao.db_conn import DBConn
import sqlite3
from datetime import datetime

class ProductsDAO:
    def __init__(self, conn=None):
        self.conn = conn or DBConn.get_conn()

    def search_by_keywords(self, keywords):
        """
        Keywords: list of terms. Apply AND semantics and case-insensitive search over name OR descr.
        Returns list of dicts with keys: pid, name, category, price, stock_count, descr
        """
        # If no keywords are provided, we return all products
        if not keywords:
            q = "SELECT pid, name, category, price, stock_count, descr FROM products"
            cur = self.conn.cursor()
            cur.execute(q)
            return [dict(r) for r in cur.fetchall()]

        # build query dynamically using parameterized placeholders
        where_clauses = [] # List to store the WHERE clauses
        params = [] # List to store the keywords parameters with wildcards
        # We loop through each keyword and create a condition for it
        # AND semantics means ALL keywords must match (not just one)
        for kw in keywords:
            # We use LOWER() to make the search case-insensitive - so "laptop" matches "Laptop"
            # We search in both the name AND description fields - if a keyword matches either, it's included
            # LIKE allows partial matching, so "lap" matches "laptop"
            clause = "(LOWER(name) LIKE ? OR LOWER(descr) LIKE ?)" # Matches the keywords in the name or description
            where_clauses.append(clause)
            # We add % wildcards before and after the keyword so it matches anywhere in the text. For example, "%lap%" will match "laptop", "overlap", "lapel", etc.
            kwparam = f"%{kw.lower()}%"
            # We add the same parameter twice because we use it for both name and description
            params.extend([kwparam, kwparam])
        # We join all the WHERE clauses with AND so ALL keywords must be found
        # This means if someone searches "laptop gaming", both words must appear somewhere
        q = "SELECT pid, name, category, price, stock_count, descr FROM products WHERE " + " AND ".join(where_clauses)
        cur = self.conn.cursor()
        cur.execute(q, params)
        return [dict(r) for r in cur.fetchall()] 
        # Returns a list of dictionaries, each representing a product

    # Get a product by its ID
    def get_product_by_pid(self, pid):
        q = "SELECT pid, name, category, price, stock_count, descr FROM products WHERE pid = ?"
        cur = self.conn.cursor()
        cur.execute(q, (pid,))
        row = cur.fetchone()
        return dict(row) if row else None

    # When a product is selected by the user, the user's session is recorded in the viewedProduct table
    def record_view(self, cid, session_no, pid):
        q = "INSERT INTO viewedProduct (cid, sessionNo, ts, pid) VALUES (?, ?, ?, ?)"
        cur = self.conn.cursor()
        # ts is stored as timestamp in format 'YYYY-MM-DD HH:MM:SS.microseconds' (e.g., '2025-05-30 15:17:53.447852')
        cur.execute(q, (cid, session_no, datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S.%f'), pid))
        # We commit the transaction so the data is saved to the database
        self.conn.commit()

    # When a user searches for a product, the search query is recorded in the search table
    def record_search(self, cid, session_no, query_text):
        q = "INSERT INTO search (cid, sessionNo, ts, query) VALUES (?, ?, ?, ?)"
        cur = self.conn.cursor()
        # ts is stored as timestamp in format 'YYYY-MM-DD HH:MM:SS.microseconds' (e.g., '2025-05-30 15:17:53.447852')
        cur.execute(q, (cid, session_no, datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S.%f'), query_text))
        self.conn.commit()

    def update_price_stock(self, pid, price, stock_count):
        # This is used by salespersons to manage product information\
        q = "UPDATE products SET price = ?, stock_count = ? WHERE pid = ?"
        cur = self.conn.cursor()
        # The WHERE clause ensures we only update the specific product we want
        cur.execute(q, (price, stock_count, pid))
        self.conn.commit()
