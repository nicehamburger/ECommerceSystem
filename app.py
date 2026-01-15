# Entry point. Usage: python3 app.py <path-to-db-file>

import sys
import os
import traceback
import tkinter as tk

def main():
    # We use a try-except block to catch any errors during startup. This ensures we can show helpful error messages and clean up properly
    try:
        # We check if the user provided a database file path as a command-line argument
        # sys.argv[0] is the script name, sys.argv[1] would be the first argument (the database file)
        if len(sys.argv) < 2:
            print("Usage: python app.py <dbfile>")
            return 1

        # We get the database file path from the command-line arguments
        dbfile = sys.argv[1]
        print(f"[DEBUG] Starting app with DB file: {dbfile}")
        # We check if the database file actually exists before trying to use it
        # This prevents errors later when we try to connect to a non-existent file
        if not os.path.exists(dbfile):
            print(f"[ERROR] Database file not found: {dbfile}")
            return 2

        # We use lazy-importing here so we can catch import errors and display them nicely
        # This means we import modules only when we need them, not at the top of the file
        import importlib
        # We dynamically import the database connection module
        # This allows us to check if it loads correctly before proceeding
        dbm = importlib.import_module('dao.db_conn')
        print(f"[DEBUG] Loaded module: {dbm.__file__}")
        # We verify that the DBConn class exists in the module
        # This helps catch typos or missing classes early
        if not hasattr(dbm, 'DBConn'):
            print(f"[ERROR] 'DBConn' not found in dao.db_conn. Available names: {sorted(n for n in dir(dbm) if not n.startswith('_'))}")
            return 3
        # We get the DBConn class from the module so we can use it
        DBConn = getattr(dbm, 'DBConn')
        # Now we import the other modules we need
        from utils.password import init_password_globals
        from gui.login_view import LoginView
        from utils.session import Session

        # We initialize the database connection with the file path
        # This sets the database filename internally so all DAOs can use it
        DBConn.initialize(dbfile)   # sets DB filename internally
        # We initialize password hashing parameters (salt, etc.)
        # This needs to be done before we can hash or verify any passwords
        init_password_globals()     # init salt/params if needed

        # We create the main Tkinter window - this is the root of our GUI application
        root = tk.Tk()
        root.title("CMPUT 291 - Mini Project I")

        # By default, Tkinter might hide exceptions that occur in button clicks or other callbacks
        # We override this behavior so we can see errors and debug them
        def _report_callback_exception(exc, val, tb):
            print("[TK ERROR] Uncaught exception in Tkinter callback:")
            traceback.print_exception(exc, val, tb)
        root.report_callback_exception = _report_callback_exception

        # We try to bring the window to the front when it starts
        # This helps ensure the user sees the application window
        try:
            # We set the window to be on top temporarily
            root.attributes('-topmost', True)
            # After 500 milliseconds, we remove the topmost attribute
            # This way the window appears in front but doesn't stay on top forever
            root.after(500, lambda: root.attributes('-topmost', False))
        except Exception:
            # If this fails (maybe on some systems), we just continue
            # It's not critical - the app will still work
            pass

        # We create a Session object to track the current user's session
        # This stores information like user ID, role, and customer ID
        session = Session()
        print("[DEBUG] Creating LoginView...")
        # We create the login view and attach it to the root window
        # The LoginView will handle login and registration
        LoginView(root, session)    # attaches itself to root
        print("[DEBUG] Entering Tk mainloop...")
        # We start the Tkinter event loop - this makes the window interactive
        # The program will stay here until the window is closed
        root.mainloop()
        print("[DEBUG] Tk mainloop exited.")
        
        # We call shutdown() to close all tracked database connections
        closed_count = DBConn.shutdown()
        if closed_count > 0:
            print(f"[DEBUG] Closed {closed_count} database connection(s).")
        
        return 0
    except Exception:
        # If anything goes wrong during startup, we catch it here
        # We print the error so the user can see what went wrong
        print("[FATAL] Unhandled exception during startup:")
        traceback.print_exc()
        # This is important - we don't want to leave connections open even if startup failed
        try:
            # We try to shut down database connections if they were initialized
            # If DBConn wasn't initialized yet, this might fail, which is why we catch exceptions
            closed_count = DBConn.shutdown()
            if closed_count > 0:
                print(f"[DEBUG] Closed {closed_count} database connection(s) during error cleanup.")
        except Exception:
            pass  # Ignore errors during cleanup
        # We ask the user to press Enter before exiting
        # This gives them time to read the error message
        try:
            input("Press Enter to exit...")
        except Exception:
            # If input() fails (maybe in some environments), we just continue
            pass
        return 99

if __name__ == "__main__":
    main()
