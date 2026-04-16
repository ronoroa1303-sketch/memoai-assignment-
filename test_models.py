from google import genai
import os
import sys

key = "AIzaSyD7dfHL4UGUmVG1mrc7-CcRztdldZxNG_I" # user's key prefix shown in .env earlier, wait I won't use it directly here if it's truncated.
key = os.getenv("GEMINI_API_KEY")

try:
    with open(".env", "r") as f:
        for line in f:
            if line.startswith("GEMINI_API_KEY="):
                key = line.split("=", 1)[1].strip()
except Exception:
    pass

print(f"Using key: {key[:10]}...")

client = genai.Client(api_key=key, http_options={'api_version': 'v1'})
for model in client.models.list():
    if "flash" in model.name:
        print(model.name)
