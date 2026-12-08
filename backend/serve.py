"""One server for a hosted demo: the built screen at /, the API at /api.

Local development does not use this file; it runs main.py and Vite.
The app has no login of its own, so every request needs a shared password
(any username), set in the APP_PASSWORD environment variable.

  uvicorn serve:site --app-dir backend --host 0.0.0.0 --port $PORT
"""

import base64
import os
import secrets
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.staticfiles import StaticFiles

from main import app as api

DIST = Path(__file__).parent.parent / "frontend" / "dist"
PASSWORD = os.environ.get("APP_PASSWORD", "")

# Fail at start, so the site is never public by accident
if not PASSWORD:
    raise RuntimeError("Set APP_PASSWORD before running the hosted server.")

site = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


def allowed(header):
    """Check an HTTP Basic 'Authorization' header against the password."""
    kind, _, value = header.partition(" ")
    if kind.lower() != "basic":
        return False
    try:
        _, _, given = base64.b64decode(value).decode("utf-8").partition(":")
    except ValueError:  # bad base64 or not text
        return False
    return secrets.compare_digest(given.encode(), PASSWORD.encode())


@site.middleware("http")
async def require_password(request: Request, call_next):
    if not allowed(request.headers.get("authorization", "")):
        return Response("Password needed", status_code=401,
                        headers={"WWW-Authenticate": 'Basic realm="BIKI demo"'})
    return await call_next(request)


site.mount("/api", api)
site.mount("/", StaticFiles(directory=DIST, html=True))
