"""Run once: cut the textbook into pieces and turn each piece into numbers.

Reads  data/sources/*.pdf
       data/knowledge_sources.json
Writes data/chunks.json    the text of each piece and where it came from
       data/vectors.npy    one row of numbers per piece, in the same order
       data/manifest.json  the settings used, so results can be reproduced

The reasons behind each choice are in DECISIONS.md.
"""

import hashlib
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from dotenv import load_dotenv
from google import genai
from google.genai import errors, types
from pypdf import PdfReader

ROOT = Path(__file__).parent.parent
DATA = ROOT / "data"

EMBED_MODEL = "gemini-embedding-001"
MAX_WORDS = 180        # largest size of one piece
OVERLAP_WORDS = 40     # most words repeated from the previous piece
BATCH_SIZE = 50        # texts sent in one request
TIMEOUT_MS = 30_000    # give up on a request after 30 seconds
RETRY_WAITS = [5, 15, 45, 65]      # seconds; the last outlasts a per-minute limit
RETRY_CODES = {429, 500, 503, 504}  # "busy, try again" errors

# The chapters we use: file name -> chapter title
BOOKS = {
    # NCERT's own file names, as downloaded from ncert.nic.in/textbook/pdf/
    "iesc104.pdf": "Describing Motion Around Us",
    "iesc106.pdf": "How Forces Affect Motion",
}


def split_sentences(text, page_number):
    """Turn one page into (sentence, page_number) pairs."""
    text = " ".join(text.split())  # remove line breaks and double spaces
    sentences = []
    for sentence in re.split(r"(?<=[.?!])\s+", text):
        words = sentence.split()
        # Tables can look like one huge sentence, so cut those by words
        for start in range(0, len(words), MAX_WORDS):
            part = " ".join(words[start:start + MAX_WORDS])
            sentences.append((part, page_number))
    return sentences


def count_words(sentences):
    return sum(len(text.split()) for text, _ in sentences)


def make_chunks(sentences, max_words=MAX_WORDS, overlap_words=OVERLAP_WORDS):
    """Group whole sentences into pieces. Each piece is a list of sentences."""
    if not 0 <= overlap_words < max_words:
        raise ValueError("overlap_words must be at least 0 and below max_words")

    chunks = []
    current = []
    for sentence in sentences:
        if current and count_words(current + [sentence]) > max_words:
            chunks.append(current)

            # Carry the last few sentences into the next piece
            carried = []
            for old in reversed(current):
                if count_words([old] + carried) > overlap_words:
                    break
                carried.insert(0, old)
            # Drop carried sentences if the new one would not fit
            while carried and count_words(carried + [sentence]) > max_words:
                carried.pop(0)
            current = carried
        current.append(sentence)

    if current:
        chunks.append(current)
    return chunks


def read_chapter(path, chapter):
    """Read one PDF and return its pieces with their source details."""
    sentences = []
    for page_number, page in enumerate(PdfReader(path).pages, start=1):
        sentences += split_sentences(page.extract_text() or "", page_number)

    if not sentences:
        raise ValueError(f"No text found in {path.name}. Is it a scanned image?")

    return [
        {
            "id": f"{path.stem}-c{number:03d}",
            "type": "textbook",
            "source": "NCERT Class 9 Science",
            "chapter": chapter,
            "pdf_page_start": chunk[0][1],
            "pdf_page_end": chunk[-1][1],
            "text": " ".join(text for text, _ in chunk),
        }
        for number, chunk in enumerate(make_chunks(sentences), start=1)
    ]


def read_supplementary(path):
    """Read our own short notes on trusted web sources, one note per piece."""
    return [
        {**note, "id": f"supp-{note['id']}", "type": "supplementary",
         "source": note["publisher"]}
        for note in json.loads(path.read_text(encoding="utf-8"))
    ]


def embed_batch(client, texts):
    """Embed one batch, retrying only when the service says it is busy."""
    for wait in RETRY_WAITS + [None]:
        try:
            result = client.models.embed_content(
                model=EMBED_MODEL,
                contents=texts,
                config=types.EmbedContentConfig(task_type="RETRIEVAL_DOCUMENT"),
            )
            break
        except errors.APIError as error:
            if error.code not in RETRY_CODES or wait is None:
                raise
            print(f"Service busy ({error.code}). Retrying in {wait}s...")
            time.sleep(wait)

    # A missing vector would silently attach numbers to the wrong text
    if len(result.embeddings) != len(texts):
        raise RuntimeError("The service returned the wrong number of vectors")
    return [item.values for item in result.embeddings]


def embed(client, texts):
    """Turn texts into vectors of length 1."""
    rows = []
    for start in range(0, len(texts), BATCH_SIZE):
        rows += embed_batch(client, texts[start:start + BATCH_SIZE])

    vectors = np.array(rows, dtype=np.float32)
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


def save(pieces, vectors, manifest):
    """Write temporary files first, so a crash cannot leave a half-written file."""
    np.save(DATA / "vectors.tmp.npy", vectors)
    for name, content in [("chunks", pieces), ("manifest", manifest)]:
        text = json.dumps(content, indent=2, ensure_ascii=False)
        (DATA / f"{name}.tmp.json").write_text(text, encoding="utf-8")

    os.replace(DATA / "vectors.tmp.npy", DATA / "vectors.npy")
    os.replace(DATA / "chunks.tmp.json", DATA / "chunks.json")
    os.replace(DATA / "manifest.tmp.json", DATA / "manifest.json")


def main():
    load_dotenv(ROOT / ".env")
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        sys.exit("No GEMINI_API_KEY in .env")

    paths = [DATA / "sources" / name for name in BOOKS]
    missing = [str(path) for path in paths if not path.exists()]
    if missing:
        sys.exit("Missing files:\n  " + "\n  ".join(missing))

    pieces = []
    for path in paths:
        pieces += read_chapter(path, BOOKS[path.name])
    notes = DATA / "knowledge_sources.json"
    pieces += read_supplementary(notes)
    print(f"Made {len(pieces)} pieces. Turning them into numbers...")

    client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=TIMEOUT_MS),
    )
    vectors = embed(client, [piece["text"] for piece in pieces])

    manifest = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "embed_model": EMBED_MODEL,
        "max_words": MAX_WORDS,
        "overlap_words": OVERLAP_WORDS,
        "pieces": len(pieces),
        # A fingerprint of each PDF, to show exactly which file was used
        "sources": {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in paths + [notes]},
    }
    save(pieces, vectors, manifest)
    print(f"Saved {len(pieces)} pieces, each with {vectors.shape[1]} numbers.")


if __name__ == "__main__":
    main()
