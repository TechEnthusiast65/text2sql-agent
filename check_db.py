import sqlite3

conn = sqlite3.connect("data/chinook.sqlite")
cur = conn.cursor()

cur.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = [row[0] for row in cur.fetchall()]
print("Tables:", tables)

cur.execute("SELECT COUNT(*) FROM Artist;")
print("Number of artists:", cur.fetchone()[0])

conn.close()