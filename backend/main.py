"""Web addresses the screen calls.

Run from D:\\BIKI:
  .venv\\Scripts\\python.exe -m uvicorn main:app --app-dir backend --port 8000
"""

import json
import logging
import time
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field

import context
import gemini
import pipeline
import retrieve
from store import NotFound, Store

LOG = Path(__file__).parent.parent / "logs" / "requests.jsonl"

app = FastAPI(title="BIKI tutor")


@lru_cache
def get_store():
    return Store()


@lru_cache
def get_index():
    return retrieve.load_index()


def get_model():
    return gemini.Gemini


class NewSession(BaseModel):
    student_id: str


class ChatRequest(BaseModel):
    student_id: str
    session_id: str
    message: str = Field(max_length=4000)
    mode: Literal["learn", "challenge", "research"] = "learn"


def record(entry):
    """Keep model, latency, tokens and failures. Message text is not logged."""
    LOG.parent.mkdir(exist_ok=True)
    entry["time"] = datetime.now(timezone.utc).isoformat()
    with LOG.open("a", encoding="utf-8") as file:
        file.write(json.dumps(entry) + "\n")


@app.get("/students")
def students(store=Depends(get_store)):
    return store.students()


@app.post("/sessions")
def new_session(body: NewSession, store=Depends(get_store)):
    try:
        return {"session_id": store.new_session(body.student_id)}
    except NotFound as error:
        raise HTTPException(404, str(error)) from error


@app.get("/sessions/{session_id}/messages")
def messages(session_id: str, student_id: str, store=Depends(get_store)):
    try:
        return store.messages(student_id, session_id)
    except NotFound as error:
        raise HTTPException(404, str(error)) from error


@app.post("/chat")
def chat(body: ChatRequest, store=Depends(get_store), make_model=Depends(get_model)):
    started = time.perf_counter()
    try:
        history = store.messages(body.student_id, body.session_id)
    except NotFound as error:
        raise HTTPException(404, str(error)) from error

    model = None
    failure = None
    try:
        model = make_model()
        result = pipeline.run(body.message, history, body.mode, model, get_index())
    except (gemini.ProviderError, context.BadModelOutput, RuntimeError) as error:
        failure = f"{type(error).__name__}: {error}"
    except Exception as error:  # anything unexpected still gets a safe reply
        logging.exception("chat failed")
        failure = type(error).__name__

    if failure:
        result = {
            "status": "error",
            "answer": "Something went wrong on our side. Please try again.",
            "citations": [], "resources": [], "retrieved": [],
            "standalone_question": None,
        }

    result["diagnostics"] = {
        "model": gemini.CHAT_MODEL,
        "embedding_model": gemini.EMBED_MODEL,
        "latency_ms": round((time.perf_counter() - started) * 1000),
        "input_tokens": model.input_tokens if model else 0,
        "output_tokens": model.output_tokens if model else 0,
        "model_calls": model.calls if model else 0,
        "error": failure,
    }
    record({"status": result["status"], "mode": body.mode, **result["diagnostics"],
            "retrieved": [p["id"] for p in result["retrieved"]]})

    # Failed turns are not saved, so retrying does not duplicate the question
    if not failure:
        store.add_exchange(
            body.student_id, body.session_id, body.message, result["answer"],
            {"status": result["status"], "citations": result["citations"],
             "resources": result["resources"]},
        )
    return result
