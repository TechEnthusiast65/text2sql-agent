import sqlite3
import time
import pandas as pd

DB_PATH = "data/chinook.sqlite"


def run_sql(sql, db_path=DB_PATH, max_rows=200, timeout_seconds=5):
    """Run a query on a read-only connection. Returns a pandas DataFrame."""
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    start = time.time()

    def stop_if_slow():
        return 1 if time.time() - start > timeout_seconds else 0

    conn.set_progress_handler(stop_if_slow, 10000)
    try:
        cur = conn.cursor()
        cur.execute(sql)
        if cur.description is None:
            return pd.DataFrame()
        columns = [d[0] for d in cur.description]
        rows = cur.fetchmany(max_rows)
        return pd.DataFrame(rows, columns=columns)
    finally:
        conn.close()


if __name__ == "__main__":
    print(run_sql("SELECT COUNT(*) AS artists FROM Artist"))
    print()
    try:
        run_sql("DELETE FROM Artist")
    except Exception as e:
        print("Blocked as expected:", e)