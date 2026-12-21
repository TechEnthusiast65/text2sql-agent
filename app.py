import streamlit as st
import plotly.express as px

from pipeline import answer
from llm import ask_llm

st.set_page_config(page_title="Text-to-SQL Analyst", page_icon="🎵")

EXAMPLES = [
    "How many artists are in the database?",
    "Which 5 artists have the most albums?",
    "Which country has the highest total sales?",
    "What are the top 5 genres by number of tracks?",
    "Delete all the artists from the database.",
]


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

question = st.text_input("Your question", key="question")

if st.button("Run", type="primary") and question.strip():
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