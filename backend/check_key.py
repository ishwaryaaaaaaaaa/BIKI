"""Phase 0 check: does our Gemini key work, and which models can it use?"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from google import genai

# .env sits one folder above this file (in D:\BIKI)
load_dotenv(Path(__file__).parent.parent / ".env")

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    sys.exit("No key found. Paste it into the .env file after GEMINI_API_KEY=")

client = genai.Client(api_key=api_key)

print("Your key works. Gemini models you can use:")
for model in client.models.list():
    if "gemini" in model.name:
        print(" ", model.name)
