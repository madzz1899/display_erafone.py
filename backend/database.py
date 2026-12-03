import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "erafone_store.db")

def get_connection():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn