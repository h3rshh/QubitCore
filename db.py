import sqlite3
import pandas as pd

DB_PATH = "quantum.db"

def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def run_select(query, params=None):
    """Run SELECT and return DataFrame or raise Exception."""
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(query) if params is None else cur.execute(query, params)
        rows = cur.fetchall()
        df = pd.DataFrame([dict(r) for r in rows])
        cur.close()
        return df
    finally:
        conn.close()

def run_write(query, params=None):
    """Run INSERT/UPDATE/DELETE and return dict with status or error."""
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(query) if params is None else cur.execute(query, params)
        conn.commit()
        lastrow = cur.lastrowid
        cur.close()
        return {"status": "ok", "lastrowid": lastrow}
    except Exception as e:
        return {"status": "error", "error": str(e)}
    finally:
        conn.close()
