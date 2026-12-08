"""The fixed pipeline: context -> retrieval -> tutor (with scope) -> check."""

import json
from pathlib import Path

import context
import retrieve
import tutor

DATA = Path(__file__).parent.parent / "data"
WIDER_LIMITS = {"textbook": 10, "supplementary": 5}
NCERT_URL ="https://ncert.nic.in/textbook/pdf/{}.pdf"


def citation(piece):
    """Build the reference from stored facts, so the model cannot invent one."""
    if piece["type"] == "textbook":
        start, end = piece["pdf_page_start"], piece["pdf_page_end"]
        pages = f"page {start}" if start == end else f"pages {start}-{end}"
        return {
            "id": piece["id"], "type": "textbook",
            "label": f"{piece['source']}, {piece['chapter']}, PDF {pages}",
            "url": NCERT_URL.format(piece["id"].split("-")[0]),
        }
    return {
        "id": piece["id"], "type": "supplementary",
        "label": f"{piece['publisher']}: {piece['title']} ({piece['published']})",
        "url": piece["url"],
    }


def resources_for(pieces, used, limit=2):
    """Suggest checked links on the same concepts as the web notes we used."""
    concepts = {p["concept"] for p in pieces if p["id"] in used and "concept" in p}
    path = DATA / "recommended_resources.json"
    items = json.loads(path.read_text(encoding="utf-8"))
    return [item for item in items if item["concept"] in concepts][:limit]


def run(message, history, mode, model, index):
    """history is the session's messages; model has ask() and embed_query()."""
    recent = [
        {"role": m["role"], "text": m["text"][:context.HISTORY_CHARS]}
        for m in history[-context.HISTORY_MESSAGES:]
    ]
    result = {"citations": [], "resources": [], "retrieved": [],
              "standalone_question": None}

    understood = context.understand(message, recent, model.ask)
    if not understood.clear:
        return {**result, "status": "clarify", "answer": understood.text}

    # Search with the question and, separately, with the textbook terms
    query = [text for text in (understood.text, understood.search_words) if text]
    # Fallback: if the evidence is not enough, widen the search once. Never loops.
    for limits in (retrieve.LIMITS, WIDER_LIMITS):
        pieces = retrieve.search(index, query, model.embed_query, limits)
        status, text, used = tutor.answer(
            message.strip(), understood.text, recent, mode, pieces, model.ask
        )
        if status != "not_covered":
            break
    return {
        **result,
        "status": status,
        "answer": text,
        "standalone_question": understood.text,
        "citations": [citation(p) for p in pieces if p["id"] in used],
        "resources": resources_for(pieces, used),
        "retrieved": [
            {"id": p["id"], "type": p["type"], "score": p["score"],
             "excerpt": p["text"][:200]}
            for p in pieces
        ],
    }
