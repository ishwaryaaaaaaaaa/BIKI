"""Pipeline step: find the pieces closest in meaning to the question.

The embedding model is passed in as `embed_query(text) -> list of numbers`,
so tests can use a fake one.
"""

import json
from pathlib import Path

import numpy as np

DATA = Path(__file__).parent.parent / "data"
LIMITS = {"textbook": 4, "supplementary": 2}  # most pieces of each kind


def load_index(data=DATA):
    """Load what ingest.py saved, and check the three files belong together."""
    try:
        pieces = json.loads((data / "chunks.json").read_text(encoding="utf-8"))
        manifest = json.loads((data / "manifest.json").read_text(encoding="utf-8"))
        vectors = np.load(data / "vectors.npy")
    except FileNotFoundError as error:
        raise RuntimeError("Search index not found. Run ingest.py first.") from error

    if not len(pieces) == len(vectors) == manifest["pieces"]:
        raise RuntimeError("Search index files do not match. Run ingest.py again.")
    return {"pieces": pieces, "vectors": vectors, "manifest": manifest}


def _scores(index, text, embed_query):
    """How close every piece is to one text."""
    query = np.array(embed_query(text), dtype=np.float32)
    if query.shape != index["vectors"].shape[1:]:
        raise RuntimeError("Question and textbook vectors have different sizes")

    length = np.linalg.norm(query)
    if length == 0:
        raise RuntimeError("The embedding model returned an empty vector")

    # Both have length 1, so this is cosine similarity: higher means closer
    return index["vectors"] @ (query / length)


def search(index, question, embed_query, limits=LIMITS):
    """Return the best pieces, highest score first, each with a "score".

    `question` is a text or a list of texts. With a list, each piece keeps its
    best score, so a short list of physics terms is not drowned by the wording
    of the question.
    """
    texts = [question] if isinstance(question, str) else question
    scores = np.max([_scores(index, text, embed_query) for text in texts], axis=0)

    found = []
    used = dict.fromkeys(limits, 0)
    for position in np.argsort(-scores):  # best first
        piece = index["pieces"][position]
        kind = piece["type"]
        if used[kind] < limits[kind]:
            used[kind] += 1
            found.append({**piece, "score": round(float(scores[position]), 4)})
    return found
