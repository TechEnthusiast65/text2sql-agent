import os
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
_api_key = os.getenv("GEMINI_API_KEY")
if not _api_key:
    try:
        import streamlit as st
        _api_key = st.secrets["GEMINI_API_KEY"]
    except Exception:
        _api_key = None
if not _api_key:
    raise RuntimeError("GEMINI_API_KEY not found. Check your .env file or app secrets.")

# Main model first, then fallbacks
MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.5-flash",
]

_client = genai.Client(
    api_key=_api_key,
    http_options=types.HttpOptions(timeout=30000),  # 30 seconds
)


def ask_llm(prompt, retries_per_model=2, wait_seconds=3):
    """Send a prompt to Gemini. Returns (text, model_name)."""
    last_error = None
    for model in MODELS:
        for attempt in range(retries_per_model):
            try:
                response = _client.models.generate_content(
                    model=model, contents=prompt
                )
                return response.text, model
            except Exception as e:
                last_error = e
                message = str(e)
                if "404" in message or "NOT_FOUND" in message:
                    break  # model unavailable, skip to the next one
                time.sleep(wait_seconds * (attempt + 1))  # wait, then retry
    raise RuntimeError(f"All models failed. Last error: {str(last_error)[:200]}")


if __name__ == "__main__":
    text, model = ask_llm("Reply with exactly: connection OK")
    print(f"[{model}] {text}")