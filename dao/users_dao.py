from dao.db_conn import DBConn
from utils.password import hash_password
import sqlite3

class UsersDAO:
    def __init__(self, conn=None):
        self.conn = conn or DBConn.get_conn()

    def get_user_by_uid(self, uid):
        # We use LEFT JOIN here because we want to get ALL users, even if they don't have a customer record Ex: salespersons
        # If there's no match, c.cid will be None, which tells us this user is not a customer
        q = "SELECT u.uid, u.pwd, u.role, c.cid FROM users u LEFT JOIN customers c ON c.cid = u.uid WHERE u.uid = ?"
        cur = self.conn.cursor()
        cur.execute(q, (uid,))
        row = cur.fetchone()
        # We return None if the user doesn't exist, so the caller can check if the user was found
        if not row:
            return None
        return dict(row)

    def get_user_by_email(self, email):
        # We use regular JOIN here because we only want users who ARE customers
        # If someone searches by email, they're looking for a customer, not a salesperson
        # Regular JOIN only returns rows where there's a match in both tables
        # This means we'll only get results if the email belongs to both a customer AND a user
        q = "SELECT c.cid, c.name, c.email, u.uid, u.role FROM customers c JOIN users u ON u.uid = c.cid WHERE c.email = ?"
        cur = self.conn.cursor()
        cur.execute(q, (email,))
        row = cur.fetchone()
        return dict(row) if row else None

    def create_customer_user(self, name, email, password):
        #Creates a new customer and user entry if email not exists. Returns (uid, cid) or False if exists.
        # We use a transaction to make sure all the database operations happen together or not at all
        # This is called "atomicity" - either everything succeeds or everything fails
        try:
            cur = self.conn.cursor()
            # We start a transaction with BEGIN so all operations are grouped together
            # If anything goes wrong, we can rollback (undo) all the changes
            cur.execute("BEGIN") 
            # We check if the email already exists before trying to create a new user
            # This prevents duplicate emails which would violate database constraints
            cur.execute("SELECT cid FROM customers WHERE email = ?", (email,))
            if cur.fetchone():
                # If the email already exists, we rollback the transaction and return False
                # This means we don't create anything, and the caller knows the registration failed
                self.conn.rollback() #Rollback the transaction if the email already exists
                return False

            # We need to generate a new user ID that doesn't exist yet
            # We use MAX(uid) to find the highest user ID, then add 1 to it
            # COALESCE handles the case where there are no users yet - if MAX returns null, we use 0
            cur.execute("SELECT COALESCE(MAX(uid), 0) + 1 AS next_uid FROM users") 
            uid = cur.fetchone()["next_uid"]
            # We hash the password instead of storing it in plain text
            # We verify passwords by hashing the input and comparing it to the stored hash
            pwd_hash = hash_password(password)
            # We insert the new user into the users table with the generated ID, hashed password, and role
            cur.execute("INSERT INTO users (uid, pwd, role) VALUES (?, ?, 'customer')", (uid, pwd_hash))

            # For customers, the customer ID (cid) is the same as the user ID (uid)
            cid = uid
            # Insert customer with explicit cid
            # We insert the customer information into the customers table
            cur.execute("INSERT INTO customers (cid, name, email) VALUES (?, ?, ?)", (cid, name, email))

            self.conn.commit()
            return (uid, cid)
        except Exception:
            # If anything goes wrong (like a database error), we rollback the transaction
            # This undoes all the changes we made, so the database stays in a consistent state
            self.conn.rollback()
            raise
