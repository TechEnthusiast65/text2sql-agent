import re
from llm import ask_llm
from schema import get_schema
from executor import run_sql
from safety import validate_sql

MAX_RETRIES = 2


def build_prompt(question, schema):
    return f"""You are an expert data analyst who writes SQLite queries.

DATABASE SCHEMA:
{schema}

RULES:
- Write exactly one SQLite SELECT query that answers the question.
- Use only tables and columns that appear in the schema above.
- Never write INSERT, UPDATE, DELETE, DROP, ALTER or CREATE.
- Join tables using the foreign keys shown in the schema.
- Dates are stored as text like '2021-01-01 00:00:00'; use strftime() for parts of a date.
- Return only the SQL query, with no explanation and no markdown.

QUESTION: {question}

SQL:"""


def build_repair_prompt(question, schema, bad_sql, error):
    return f"""You are an expert data analyst who writes SQLite queries.

DATABASE SCHEMA:
{schema}

A query was written for the question below, but it failed.

QUESTION: {question}

FAILED SQL:
{bad_sql}

ERROR:
{error}

Write a corrected SQLite SELECT query. Use only tables and columns that appear
in the schema. Return only the SQL query, with no explanation and no markdown.

CORRECTED SQL:"""


def clean_sql(text):
    """Remove markdown code fences and extra whitespace from the AI's reply."""
    text = text.strip()
    match = re.search(r"```(?:sql)?\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
    if match:
        text = match.group(1)
    return text.strip()


def answer(question, sample_rows=2, max_retries=MAX_RETRIES, first_sql=None):
    """Question -> SQL -> validate -> run, with self-correction on failure.

    first_sql lets us force a starting query (used only for testing the retry loop).
    """
    schema = get_schema(sample_rows=sample_rows)
    attempts = []
    model = "forced"

    try:
        if first_sql is None:
            raw, model = ask_llm(build_prompt(question, schema))
            sql = clean_sql(raw)
        else:
            sql = first_sql

        for attempt in range(max_retries + 1):
            error, df = None, None
            ok, message = validate_sql(sql)
            if not ok:
                error = message
                not_sql = not re.match(r"\s*(select|with)\b", sql, re.IGNORECASE)
                if not_sql:
                    error = "The AI did not return a SQL query (it declined or answered in words)."
                if message.startswith("Only SELECT") or not_sql:
                    # Unsafe or non-SQL reply: refuse instead of trying to repair it
                    attempts.append({"sql": sql, "error": error})
                    return {"question": question, "sql": sql, "result": None,
                            "model": model, "attempts": attempts,
                            "success": False, "blocked": True}
            else:
                try:
                    df = run_sql(sql)
                except Exception as e:
                    error = str(e)

            attempts.append({"sql": sql, "error": error})

            if error is None:
                return {"question": question, "sql": sql, "result": df,
                        "model": model, "attempts": attempts, "success": True}

            if attempt < max_retries:
                raw, model = ask_llm(build_repair_prompt(question, schema, sql, error))
                sql = clean_sql(raw)
    except Exception as e:  # for example, every AI model was unavailable
        attempts.append({"sql": None, "error": f"AI call failed: {str(e)[:150]}"})

    return {"question": question, "sql": attempts[-1]["sql"], "result": None,
            "model": model, "attempts": attempts, "success": False}


def show(result):
    print(f"Question: {result['question']}")
    print(f"Success: {result['success']} | Attempts used: {len(result['attempts'])}")
    for i, a in enumerate(result["attempts"], start=1):
        print(f"  Attempt {i}: {a['sql']}")
        if a["error"]:
            print(f"    -> error: {a['error'][:120]}")
    if result["result"] is not None:
        print(result["result"])
    print("-" * 50)


if __name__ == "__main__":
    # 1. Normal questions
    for q in [
        "How many artists are in the database?",
        "Which 5 artists have the most albums?",
    ]:
        show(answer(q))

    # 2. An unsafe request: the AI may refuse, or the validator will block it
    show(answer("Delete all the artists from the database."))

    # 3. Forced bad query (misspelled column) to prove self-correction works
    show(answer("List the first 3 artist names.",
                first_sql="SELECT Nme FROM Artist LIMIT 3"))