import datetime
import threading

import streamlit as st
import plotly.express as px

from pipeline import answer
from llm import ask_llm

st.set_page_config(page_title="Text-to-SQL Analyst", page_icon="🎵")

SESSION_LIMIT = 15   # questions per visitor session
DAILY_LIMIT = 150    # questions per day for the whole app
MAX_QUESTION_CHARS = 300

EXAMPLES = [
    "How many artists are in the database?",
    "Which 5 artists have the most albums?",
    "Which country has the highest total sales?",
    "What are the top 5 genres by number of tracks?",
    "Delete all the artists from the database.",
]


@st.cache_resource
def usage_tracker():
    """One counter shared by every visitor while the app is running."""
    return {"day": None, "count": 0, "lock": threading.Lock()}


def try_use_quota():
    """Returns (allowed, message). Counts the question if allowed."""
    if st.session_state.get("used", 0) >= SESSION_LIMIT:
        return False, (f"You have reached the limit of {SESSION_LIMIT} questions "
                       "for this session. Thanks for trying the demo!")
    tracker = usage_tracker()
    with tracker["lock"]:
        today = datetime.date.today().isoformat()
        if tracker["day"] != today:
            tracker["day"] = today
            tracker["count"] = 0
        if tracker["count"] >= DAILY_LIMIT:
            return False, ("The demo has reached its daily limit to stay within free "
                           "API quotas. Please try again tomorrow.")
        tracker["count"] += 1
    st.session_state.used = st.session_state.get("used", 0) + 1
    return True, ""


def set_question(q):
    st.session_state.question = q


def draw_chart(df):
    """Draw a bar chart only when there is one label column and one number column."""
    numeric = df.select_dtypes("number").columns.tolist()
    labels = [c for c in df.columns if c not in numeric]
    if len(df) < 2 or len(df) > 50 or not numeric or not labels:
        return
    fig = px.bar(df, x=labels[0], y=numeric[0])
    st.plotly_chart(fig)


def explain(question, sql, df):
    prompt = (
        f"Question: {question}\n"
        f"SQL used: {sql}\n"
        f"Result (first rows):\n{df.head(10).to_string(index=False)}\n\n"
        "In one or two plain sentences, answer the question using only this result. "
        "Do not invent numbers."
    )
    text, _ = ask_llm(prompt)
    return text


st.title("Ask your database")
st.caption(
    "Ask a question in plain English about the Chinook music store database. "
    "The app writes SQL, checks it is safe, and runs it on a read-only connection."
)

with st.sidebar:
    st.header("Try an example")
    for ex in EXAMPLES:
        st.button(ex, on_click=set_question, args=(ex,))
    st.divider()
    use_explanation = st.toggle("Explain the result in words", value=True)
    st.caption(f"Questions used this session: {st.session_state.get('used', 0)} / {SESSION_LIMIT}")

question = st.text_input("Your question", key="question", max_chars=MAX_QUESTION_CHARS)

if st.button("Run", type="primary") and question.strip():
    allowed, limit_message = try_use_quota()
    if not allowed:
        st.warning(limit_message)
    else:
        with st.spinner("Thinking..."):
            result = answer(question.strip())

        if result["success"]:
            st.subheader("SQL used")
            st.code(result["sql"], language="sql")

            df = result["result"]
            st.subheader("Result")
            if df.empty:
                st.info("The query ran correctly but returned no rows.")
            else:
                st.dataframe(df)
                draw_chart(df)
                if use_explanation:
                    try:
                        st.write(explain(question, result["sql"], df))
                    except Exception:
                        st.caption("Could not generate an explanation this time.")

            retries = len(result["attempts"]) - 1
            if retries > 0:
                st.caption(f"The first query failed, so it was automatically corrected ({retries} retry).")
            st.caption(f"Model: {result['model']}")
        else:
            st.error("This question could not be answered.")
            last_error = result["attempts"][-1]["error"]
            st.write(f"Reason: {last_error}")
            st.caption("This app only answers read-only questions about the data.")