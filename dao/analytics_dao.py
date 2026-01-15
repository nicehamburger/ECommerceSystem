#Analytics queries used by salesperson: weekly sales report, top-selling products (with ties).

from dao.db_conn import DBConn
from datetime import datetime, timedelta

class AnalyticsDAO:
    def __init__(self, conn=None):
        self.conn = conn or DBConn.get_conn()

    def weekly_sales_report(self):
        # computes metrics for the last 7 days
        cur = self.conn.cursor()
        # odate is stored as date only in format 'YYYY-MM-DD', so we use date().isoformat() for comparison
        since = (datetime.utcnow() - timedelta(days=7)).date().isoformat()
        # We use DISTINCT so if the same order appears multiple times, we only count it once
        # The ? is a placeholder for the date - this prevents SQL injection attacks
        cur.execute("SELECT COUNT(DISTINCT ono) AS ordercnt FROM orders WHERE odate >= ?", (since,))
        # fetchone() gets the first (and only) row from our query result
        # We access the column by name 'ordercnt' which we named in the SQL query
        ordercnt = cur.fetchone()['ordercnt']

        # Distinct products sold
        # We JOIN orderlines with orders because product info is in orderlines, but date is in orders
        cur.execute("""
            SELECT COUNT(DISTINCT ol.pid) AS products_sold
            FROM orderlines ol JOIN orders o ON ol.ono = o.ono
            WHERE o.odate >= ?
        """, (since,))
        products_sold = cur.fetchone()['products_sold']
        # We use DISTINCT because a customer might have placed multiple orders, but we only want to count them once
        cur.execute("SELECT COUNT(DISTINCT cid) AS customers FROM orders WHERE odate >= ?", (since,))
        customers = cur.fetchone()['customers']
        # Total sales amount
        # We multiply quantity (qty) by unit price (uprice) for each item, then SUM all of them
        cur.execute("""
            SELECT SUM(ol.qty * ol.uprice) AS total_sales
            FROM orderlines ol JOIN orders o ON ol.ono = o.ono
            WHERE o.odate >= ?
        """, (since,))
        # If there's no data, SUM returns null, so we use 'or 0.0' to default to zero instead
        total_sales = cur.fetchone()['total_sales'] or 0.0
        # We check if customers is greater than 0 before dividing, because dividing by zero causes an error
        # If there are no customers, we return 0.0 instead of crashing
        avg_per_customer = (total_sales / customers) if customers else 0.0

        # We put all our calculated numbers into a dictionary so we can return them together
        report = {
            "orders": ordercnt,
            "products_sold": products_sold,
            "customers": customers,
            "total_sales": total_sales,
            "avg_per_customer": avg_per_customer
        }
        return report

    def top_by_orders(self, limit=3):
        #Returns list of (pid, name, order_count). Includes ties at position 'limit' (i.e., if rank 3 ties, include all).
        
        cur = self.conn.cursor()
        # We use LEFT JOIN instead of regular JOIN because we want to include ALL products
        # Even if a product has never been ordered, it will still appear with a count of 0
        # LEFT JOIN keeps all rows from the left table (products) even if there's no match
        cur.execute("""
            SELECT p.pid, p.name, COUNT(DISTINCT ol.ono) AS order_count
            FROM products p
            LEFT JOIN orderlines ol ON p.pid = ol.pid
            GROUP BY p.pid, p.name
            ORDER BY order_count DESC
        """)
        # We convert each row to a dictionary so we can access columns by name instead of position
        # This makes our code easier to read and less likely to break if column order changes
        rows = [dict(r) for r in cur.fetchall()]
        # If there are no products at all, we return an empty list instead of trying to process it
        if not rows:
            return []

        # find cutoff at rank 'limit' (1-based)
        # We need to find the cutoff value to include ties - if 3 products all have the same count at rank 3, we include all
        if len(rows) < limit:
            # If we have fewer products than the limit, we include all of them
            # rows[-1] means the last item in the list (negative numbers count from the end)
            cutoff = rows[-1]['order_count']
        else:
            # We subtract 1 because lists start at 0, but ranks start at 1
            # So rank 3 is actually at position 2 in our list (0, 1, 2)
            cutoff = rows[limit-1]['order_count']

        # We include all products whose order_count is greater than or equal to the cutoff
        # This way, if multiple products tie at the cutoff value, we include all of them
        results = [r for r in rows if r['order_count'] >= cutoff]
        return results

    def top_by_views(self, limit=3):
        cur = self.conn.cursor()
        # We use LEFT JOIN to include all products, even ones that have never been viewed
        # This way every product appears in our results, with a view_count of 0 if it hasn't been viewed
        cur.execute("""
            SELECT p.pid, p.name, COUNT(v.pid) AS view_count
            FROM products p
            LEFT JOIN viewedProduct v ON p.pid = v.pid
            GROUP BY p.pid
            ORDER BY view_count DESC
        """)
        # We convert rows to dictionaries so we can access columns by name instead of position
        rows = [dict(r) for r in cur.fetchall()]
        if not rows:
            return []
        if len(rows) < limit:
            cutoff = rows[-1]['view_count']
        else:
            # We subtract 1 because array positions start at 0, but ranks start at 1
            # So to get rank 3, we need position 2 (0, 1, 2)
            cutoff = rows[limit-1]['view_count']
        # We include all products whose view_count is at least the cutoff value
        # This way, if multiple products tie at the cutoff, we include all of them
        return [r for r in rows if r['view_count'] >= cutoff]
