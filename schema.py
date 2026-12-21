import sqlite3

DB_PATH = "data/chinook.sqlite"

def get_schema(db_path=DB_PATH, sample_rows=0):
    """Return the database layout as text the AI can read."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.execute(
        "SELECT name, sql FROM sqlite_master "
        "WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;"
    )
    parts = []
    for name, create_sql in cur.fetchall():
        parts.append(create_sql.strip() + ";")
        if sample_rows > 0:
            cur.execute(f'SELECT * FROM "{name}" LIMIT {int(sample_rows)};')
            columns = [d[0] for d in cur.description]
            parts.append(f"-- Sample rows from {name} ({', '.join(columns)}):")
            for row in cur.fetchall():
                parts.append(f"-- {row}")
        parts.append("")  # blank line between tables

    conn.close()
    return "\n".join(parts)


if __name__ == "__main__":
    schema = get_schema(sample_rows=2)
    print(schema)
    print(f"Schema length: {len(schema)} characters")