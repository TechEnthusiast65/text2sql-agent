import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise SystemExit("GEMINI_API_KEY not found. Check your .env file.")

MODELS = [
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.5-flash-lite",
    "gemini-3.6-flash",
]

client = genai.Client(
    api_key=api_key,
    http_options=types.HttpOptions(timeout=20000),  # give up after 20 seconds
)

for model in MODELS:
    try:
        print(f"Trying {model} ...")
        response = client.models.generate_content(
            model=model,
            contents="Reply with exactly: connection OK",
        )
        print("Success:", response.text)
        break
    except Exception as e:
        print(f"Failed ({type(e).__name__}): {str(e)[:150]}")