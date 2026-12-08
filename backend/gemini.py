"""The only file that calls Gemini: timeout, retry, errors and token counts."""

import os
import time
from pathlib import Path

import httpx2  # the web library google-genai uses
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

load_dotenv(Path(__file__).parent.parent / ".env")

CHAT_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
EMBED_MODEL = "gemini-embedding-001"
TIMEOUT_MS = 30_000
RETRY_WAITS = [2, 5]  # short, because a student is waiting
RETRY_CODES = {429, 500, 503, 504}


class ProviderError(Exception):
    """Gemini could not be reached or refused. Not the student's fault."""


class Gemini:
    """Make one of these per request, so token counts are not mixed up."""

    def __init__(self, client=None):
        if client is None:
            key = os.getenv("GEMINI_API_KEY")
            if not key:
                raise ProviderError("No GEMINI_API_KEY in .env")
            client = genai.Client(
                api_key=key, http_options=types.HttpOptions(timeout=TIMEOUT_MS)
            )
        self.client = client
        self.input_tokens = 0
        self.output_tokens = 0
        self.calls = 0

    def _call(self, function, **arguments):
        for wait in RETRY_WAITS + [None]:
            try:
                self.calls += 1
                return function(**arguments)
            except errors.APIError as error:
                if error.code not in RETRY_CODES or wait is None:
                    # Only the code is passed on, never request details or the key
                    raise ProviderError(f"Gemini error {error.code}") from error
                time.sleep(wait)
            except httpx2.HTTPError as error:
                raise ProviderError("Gemini did not respond in time") from error

    def ask(self, instructions, content, schema):
        """Return the model's reply as JSON text that follows the schema."""
        response = self._call(
            self.client.models.generate_content,
            model=CHAT_MODEL,
            contents=content,
            config=types.GenerateContentConfig(
                system_instruction=instructions,
                response_mime_type="application/json",
                response_json_schema=schema,
                temperature=0.2,
                max_output_tokens=2000,
            ),
        )
        usage = response.usage_metadata
        if usage:
            self.input_tokens += usage.prompt_token_count or 0
            self.output_tokens += (usage.candidates_token_count or 0) + (
                usage.thoughts_token_count or 0
            )
        return response.text or ""

    def embed_query(self, text):
        response = self._call(
            self.client.models.embed_content,
            model=EMBED_MODEL,
            contents=[text],
            config=types.EmbedContentConfig(task_type="RETRIEVAL_QUERY"),
        )
        return response.embeddings[0].values
