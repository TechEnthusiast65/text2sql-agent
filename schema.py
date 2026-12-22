import re
import sqlite3

DB_PATH = "data/chinook.sqlite"


def _strip_comments(create_sql):
    """Remove -- comments from a CREATE TABLE statement."""
    lines = [re.sub(r"\s*--.*$", "", line) for line in create_sql.splitlines()]
    return "\n".join(line for line in lines if line.strip())


def get_schema(db_path=DB_PATH, sample_rows=0, strip_comments=False):
    """Return the database layout as text the AI can read."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.execute(
        "SELECT name, sql FROM sqlite_master "
        "WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name;"
    )
    parts = []
    for name, create_sql in cur.fetchall():
        if strip_comments:
            create_sql = _strip_comments(create_sql)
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