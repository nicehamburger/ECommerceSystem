# Handles login/registration logic. Talks to users_dao and switches login GUI to customer or salesperson views

import sqlite3
from dao.users_dao import UsersDAO
from gui.customer_view import CustomerView
from gui.salesperson_view import SalespersonView
from utils.password import hash_password, verify_password
from utils.validators import validate_email, validate_nonempty

class AuthController:

    def __init__(self, session, view):
        # Store the session and view references, and initialize the users DAO for database operations
        self.session = session
        self.view = view
        self.users = UsersDAO()

    def login(self, uid, password):
        # Validate that the user ID is not empty
        if not uid or not uid.strip():
            self.view.show_error("User ID cannot be empty.")
            return
        # Validate that the password is not empty
        if not password or not password.strip():
            self.view.show_error("Password cannot be empty.")
            return

        # Fetch the user from the database using the user ID
        user = self.users.get_user_by_uid(uid)
        if not user:
            self.view.show_error("User not found.")
            return

        # Verify the password against the stored hash
        stored_hash = user['pwd']
        if not verify_password(password, stored_hash):
            self.view.show_error("Invalid credentials.")
            return

        # Set the session with user details including role and customer ID if applicable
        role = user['role']
        cid = user.get('cid')
        # Start the session
        self.session.start(uid=uid, role=role, cid=cid)
        self.view.show_info("Login successful.")

        # Destroy the login view and open the appropriate view based on user role
        self.view.frame.destroy()
        if role == 'customer':
            CustomerView(self.view.root, self.session)
        else:
            SalespersonView(self.view.root, self.session)

    def open_register_dialog(self):
        # Open a registration dialog using tkinter simpledialog
        import tkinter as tk
        from tkinter import simpledialog
        root = self.view.root
        
        # Get and validate the user's name
        name = simpledialog.askstring("Register", "Name:", parent=root)
        if name is None:
            return  # user cancelled
        if not validate_nonempty(name):
            self.view.show_error("Name cannot be empty.")
            return
        
        # Get and validate the user's email address
        email = simpledialog.askstring("Register", "Email:", parent=root)
        if email is None:
            return  # user cancelled
        if not validate_email(email):
            self.view.show_error("Email cannot be empty and must be valid.")
            return
        
        # Get and validate the user's password
        password = simpledialog.askstring("Register", "Password:", parent=root, show='*')
        if password is None:
            return  # user cancelled
        if not validate_nonempty(password):
            self.view.show_error("Password cannot be empty.")
            return

        # Attempt to create the user via DAO
        try:
            # Create the customer user in the database
            created = self.users.create_customer_user(name=name, email=email, password=password)
        except sqlite3.IntegrityError as e:
            # Handle database constraint violations (e.g., duplicate email)
            self.view.show_error(f"Registration failed due to a database constraint: {e}")
            return
        except Exception as e:
            # Handle any other unexpected errors during registration
            self.view.show_error(f"Registration failed: {e}")
            return
        if not created:
            self.view.show_error("Registration failed: email already exists.")
            return
        self.view.show_info("Registration successful. You are now logged in.")
        
        # Set the session with the returned user ID and customer ID, then switch to customer view
        uid, cid = created
        self.session.start(uid=uid, role='customer', cid=cid)
        self.view.frame.destroy()
        CustomerView(self.view.root, self.session)
