# login/registration window that delegates logic to auth_controller

import tkinter as tk
from tkinter import messagebox
from gui.widgets import LabeledEntry
from controllers.auth_controller import AuthController

class LoginView:
    def __init__(self, root, session):
        self.root = root
        self.session = session
        # Create the AuthController which performs login/registration logic
        # We pass self so the controller can call back to show messages
        self.auth = AuthController(session, self)

        self.frame = tk.Frame(root, padx=12, pady=12)
        self.frame.pack()

        tk.Label(self.frame, text="Login").grid(row=0, column=0, columnspan=2)

        self.uid_entry = LabeledEntry(self.frame, "User ID:", 1)
        # Password field uses show='*' to hide input characters
        self.pwd_entry = LabeledEntry(self.frame, "Password:", 2, show="*")

        # Buttons delegate actions to local callbacks which call the controller
        tk.Button(self.frame, text="Login", command=self.on_login).grid(row=3, column=0)
        tk.Button(self.frame, text="Register", command=self.open_register).grid(row=3, column=1)
        tk.Button(self.frame, text="Exit", command=self.on_exit).grid(row=4, column=0, columnspan=2, pady=(8,0))

    def on_login(self):
        uid = self.uid_entry.get().strip()
        pwd = self.pwd_entry.get().strip()
        # Ask the controller to attempt login with the provided credentials
        self.auth.login(uid, pwd)

    def open_register(self):
        # Ask the controller to open the registration dialog
        self.auth.open_register_dialog()

    def on_exit(self):
        self.root.quit()

    # Callbacks used by AuthController
    def show_error(self, msg):
        messagebox.showerror("Error", msg)

    def show_info(self, msg):
        messagebox.showinfo("Info", msg)