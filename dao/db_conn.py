import sqlite3

class DBConn:
    # We use a class variable (shared by all instances) to store the database file path
    # private variable - we don't want others to access it directly
    _dbfile = None
    # We track all connections we create so we can close them when the application shuts down
    _connections = set()

    @classmethod
    def initialize(cls, dbfile):
        # @classmethod means this method belongs to the class itself, not to individual instances
        # We use this so we can call DBConn.initialize() without creating an object first
        cls._dbfile = dbfile

    @classmethod
    def get_conn(cls):
        # We raise an error to tell the programmer they forgot to initialize the connection first
        if not cls._dbfile:
            raise RuntimeError("DBConn not initialized: call DBConn.initialize(path)")
        # We create a new connection to the database file
        conn = sqlite3.connect(cls._dbfile)
        # We track this connection so we can close it later when the application shuts down
        cls._connections.add(conn)

        # We set row_factory to sqlite3.Row so that when we get data back, we can access columns by name
        # Instead of using numbers like row[0], we can use names like row['name'] which is much easier
        conn.row_factory = sqlite3.Row 

        # Foreign keys make sure data stays consistent - like if we delete a product, we can't have orders pointing to it
        # By default, SQLite has this turned off for backwards compatibility, so we turn it on
        conn.execute("PRAGMA foreign_keys = ON")

        return conn

    @classmethod
    def shutdown(cls):
        # We close all tracked connections when the application shuts down
        # This is good practice to ensure all database resources are properly released
        # We iterate through all connections and close them, ignoring any errors
        closed_count = 0
        for conn in cls._connections:
            try:
                # We try to close the connection
                # If it's already closed (e.g., by Session class), this will raise an exception which we catch
                conn.close()
                closed_count += 1
            except Exception:
                # If closing a connection fails (already closed or other error), we continue closing the others
                # This is safe because some connections like those in Session are closed immediately after use
                pass
        # We clear the set after closing all connections
        cls._connections.clear()
        return closed_count
