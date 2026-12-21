import sqlglot
from sqlglot import exp


def validate_sql(sql):
    """Check that SQL is a single read-only query. Returns (is_ok, message)."""
    try:
        statements = sqlglot.parse(sql, read="sqlite")
    except Exception as e:
        return False, f"SQL could not be parsed: {str(e)[:150]}"

    statements = [s for s in statements if s is not None]
    if len(statements) != 1:
        return False, "Exactly one SQL statement is allowed."

    if not isinstance(statements[0], (exp.Select, exp.Union)):
        return False, "Only SELECT queries are allowed."

    return True, "OK"


if __name__ == "__main__":
    tests = [
        "SELECT COUNT(*) FROM Artist",
        "SELECT * FROM Track WHERE Name LIKE '%delete%'",
        "DELETE FROM Artist",
        "DROP TABLE Album",
        "SELECT 1; DROP TABLE Artist",
        "SELECT FROM WHERE",
    ]
    for t in tests:
        print(validate_sql(t), "<-", t)