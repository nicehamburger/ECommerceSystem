# Track the current user session and record it in the sessions table

from datetime import datetime
from dao.db_conn import DBConn

class Session:

    # Initialize an empty session
    def __init__(self):
        self.uid = None
        self.role = None
        self.cid = None
        self.session_no = None

    # Start a new session
    def start(self, uid, role, cid=None):
        # Save basic session info
        self.uid = uid
        self.role = role
        self.cid = cid

        # If this session is for a customer, create a DB record.
        if cid is not None:
            conn = DBConn.get_conn()
            try:
                cur = conn.cursor()
                # Compute the next session number for this customer
                # We ask the DB for the current max sessionNo for this cid and add 1.
                cur.execute(
                    "SELECT COALESCE(MAX(sessionNo), 0) + 1 AS next_no FROM sessions WHERE cid = ?",
                    (cid,),
                )
                next_no = cur.fetchone()["next_no"]
                self.session_no = next_no

                # Insert a new session row with the start time
                # start_time is stored as datetime in format 'YYYY-MM-DD HH:MM:SS.microseconds' (e.g., '2025-05-30 15:17:53.447852')
                cur.execute(
                    "INSERT INTO sessions (cid, sessionNo, start_time) VALUES (?, ?, ?)",
                    (cid, next_no, datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S.%f')),
                )
                conn.commit()
            finally:
                conn.close()
        else:
            # No session number for salespersons (only customers have session tracking in the database)
            self.session_no = None

    # End the current session
    def end(self):
        # If we have a customer session, set its end_time in the DB.
        if self.cid is not None and self.session_no is not None:
            conn = DBConn.get_conn()
            try:
                cur = conn.cursor()
                # Update end_time only for the open session row (end_time IS NULL)
                # end_time is stored as datetime in format 'YYYY-MM-DD HH:MM:SS.microseconds' (e.g., '2025-05-30 15:17:53.447852')
                cur.execute(
                    "UPDATE sessions SET end_time = ? WHERE cid = ? AND sessionNo = ? AND end_time IS NULL",
                    (datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S.%f'), self.cid, self.session_no),
                )
                conn.commit()
            finally:
                conn.close()

        # Clear all in-memory session fields.
        self.uid = None
        self.role = None
        self.cid = None
        self.session_no = None